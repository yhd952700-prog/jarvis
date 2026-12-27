; ==========================================================================
; Jarvis · 贾维斯 —— Windows 安装器（Inno Setup 6）
;
; 设计口径（与产品负责人确认的硬要求一致）：
;   1) 默认装到 D 盘：程序 D:\Jarvis，数据 D:\JarvisData —— **两者必须分离**
;      （数据不在程序目录里，卸载删程序目录不会带走账号与 Key）；
;   2) 数据目录默认写 D:\JarvisData，并在向导的「数据目录」页显式展示、可改选。
;      升级/覆盖安装时按「注册表 DataDir → data-dir.txt → 旧默认位置探测」找
;      已有目录：只要候选里已有账号/员工/记忆等真实数据，就必须优先老目录并
;      在日志写明来源；**绝不**在空路径上新建空库冒充老目录。记录到的目录都
;      不可用时让用户在这一页选择，没有可写目录就不放行安装。
;      例外：整机**没有任何可用非系统盘**（只有 C 盘）时，数据目录自动落到
;      %LOCALAPPDATA%\Jarvis\data、备份落到 %LOCALAPPDATA%\Jarvis\backups，
;      安装继续，并在首屏与「数据目录」页明确告知「数据与备份都在 C 盘」。
;      程序目录 D 盘不可用时的回退保持原样：有管理员权限 → %ProgramFiles%\Jarvis，
;      否则 → %LOCALAPPDATA%\Programs\Jarvis（不需要提权、不会装到一半失败）；
;   3) 老用户（原先装在 C 盘）覆盖安装/升级默认沿用上次登记的位置（程序目录取
;      InstallLocation，数据目录取注册表 DataDir → data-dir.txt → 旧默认探测），
;      但会在「数据目录」页显示出来；用户可在这里改到别处（旧数据不会自动搬过去）；
;   4) 卸载默认**保留**用户数据，只有用户在卸载时明确勾选并要求二次确认，
;      才会按 marker 记录的实际数据目录删除（不再写死 C 盘那个路径）。
;
; 构建：packaging\build_windows_installer.ps1（会传 /DAppVersion=...）。
; 直接编译：iscc /DAppVersion=2.0.2 installer\jarvis.iss
; ==========================================================================

#ifndef AppVersion
  #define AppVersion "2.0.2"
#endif

#ifndef PayloadDir
  #define PayloadDir "..\dist\payload\app"
#endif

; 产物输出目录。默认仍是 ..\dist\installer（正式出包路径）；沙箱验证时用
; /DSetupOutputDir=D:\cache\temp\... 指到临时目录，保证验证不会在 dist\installer
; 里留下任何成品。ISCC 的 /O 参数在 6.x 上不会覆盖 [Setup] OutputDir，故用宏。
#ifndef SetupOutputDir
  #define SetupOutputDir "..\dist\installer"
#endif

; 0.1.0 及更早版本的默认数据目录（旧数据"原地"所在）。做成可覆盖的宏只为
; 验收：沙箱编译时用 /DLegacyDataDir=D:\cache\temp\... 指向临时目录，
; 避免把测试数据写进真实用户的 %LOCALAPPDATA%\Jarvis\data。正式包不传该宏，
; 取值与历史版本完全一致。
#ifndef LegacyDataDir
  #define LegacyDataDir "{localappdata}\Jarvis\data"
#endif

; 安装包内最深一条相对路径的字符数（由 packaging\build_windows_installer.ps1
; 在清理完 __pycache__ 等运行残留后实测注入）。用于在安装前预检 MAX_PATH：
; 目标目录 + 这条最深路径一旦超过 259 个字符，安装必然中途失败，必须提前
; 给中文可行动提示，而不是装到一半报错。手工直接编译时用保守默认值。
#ifndef MaxPayloadPathLen
  #define MaxPayloadPathLen "160"
#endif

#define AppName "Jarvis · 贾维斯"
; 发布者唯一口径（第七十四批 C）：与 NSI 登记 Publisher/CompanyName
; 及签名证书 CN=LIUHAO GLOBAL 一致。此前本面写 "Jarvis"，应用和
; 功能/winget/Intune 按发布者匹配会把同一产品看成两个厂商；
; 旧 _is1 登记的陈旧 Publisher 由 PS1/ISS 同目录同步回填。
#define AppPublisher "LIUHAO GLOBAL"
; GUID 只在这里维护一份：AppId 与卸载键路径都从它派生，避免两处写死后不同步
; （不同步会让升级读不到 DataDir，进而丢数据目录）。
; 沙箱验证会用 /DAppIdGuid=<另一个 GUID> 编译，避免测试安装写进真实产品的
; HKCU 卸载键；默认值必须保持真实产品 GUID 不变。
#ifndef AppIdGuid
  #define AppIdGuid "8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90"
#endif
#define AppIdValue "{{" + AppIdGuid + "}"

[Setup]
AppId={#AppIdValue}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
; 发布者/更新链接登记（第七十九批 C）：公网发布页是 README 声明的
; 获取与安装唯一入口，但三面卸载登记此前都不写 URLInfoAbout/
; URLUpdateInfo，应用和功能详情里发布者网站与更新信息无链接。
; 本面声明 AppPublisherURL/AppUpdatesURL，Inno 自动写进本面 _is1
; 登记；NSI 面自写两值，旧登记由 PS1/ISS 换面覆盖同目录同步
; 回填（63C 同段），zip 面无卸载器不新建入口。
AppPublisherURL=https://yhd952700-prog.github.io/liuhao-release/
AppUpdatesURL=https://yhd952700-prog.github.io/liuhao-release/
; 支持链接登记（第八十批 C）：79C 补齐发布者/更新链接后，三面
; 卸载登记仍都不写 HelpLink，应用和功能详情里支持/帮助无链接，
; 用户出问题只能自己找发布页。本面声明 AppSupportURL，Inno 自动
; 写进本面 _is1 登记的 HelpLink；NSI 面自写该值，旧登记由
; PS1/ISS 换面覆盖同目录同步回填（63C 同段），zip 面无卸载器
; 不新建入口，三面同一公网发布页 URL。
AppSupportURL=https://yhd952700-prog.github.io/liuhao-release/
; 产品说明登记（第八十二批 C）：链接与显示名补齐后，三面卸载
; 登记仍都不写 Comments，应用和功能详情里无产品说明。本面声明
; AppComments，Inno 自动写进本面 _is1 登记的 Comments；NSI 面
; 自写该值，旧登记由 PS1/ISS 换面覆盖同目录同步回填（63C 同
; 段），zip 面无卸载器不新建入口，三面同一产品一句话。
AppComments=Jarvis · 贾维斯 AI 员工平台
; 联系方式登记（第八十三批 C）：链接、显示名与产品说明补齐后，
; 三面卸载登记仍都不写 Contact，应用和功能详情里无联系方式。
; 本面声明 AppContact，Inno 自动写进本面 _is1 登记的 Contact；
; NSI 面自写该值，旧登记由 PS1/ISS 换面覆盖同目录同步回填
; （63C 同段），zip 面无卸载器不新建入口，三面同一联系方式
; （公司邮箱 + WhatsApp）。
AppContact=info@liuhaoglobal.com · WhatsApp +852 9871 8421
; 支持电话登记（第八十四批 C）：83C 补 Contact 后，三面卸载
; 登记仍都不写 HelpTelephone，应用和功能支持信息里支持电话
; 一栏空白。本面声明 AppSupportPhone，Inno 自动写进本面 _is1
; 登记的 HelpTelephone；NSI 面自写该值，旧登记由 PS1/ISS
; 换面覆盖同目录同步回填（63C 同段），zip 面无卸载器不新建
; 入口，三面同一支持电话（明示 WhatsApp，不冒充语音电话）。
AppSupportPhone=WhatsApp +852 9871 8421
DefaultDirName=D:\Jarvis
DefaultGroupName=Jarvis
; D 盘可用时：装到 D:\Jarvis + 只写 HKCU，不需要管理员，UAC 不会弹。
; D 盘不可用时：回退到 %ProgramFiles%\Jarvis，[Code] 会带 /ALLUSERS 自重拉并提权。
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=commandline
UsePreviousAppDir=yes
; 必须保持 no：升级时组名恒为 DefaultGroupName（或命令行 /GROUP=），
; 不沿用上一次安装记录的组名，避免旧记录把组名带偏。
; 注意：2026-11-08「验收安装改坏真实用户开始菜单」的**真正根因**是下一行
; 的程序组页被禁用（实测：DisableProgramGroupPage=yes 时 Inno 无视 /GROUP=），
; 这条 directive 只是防御，光改它并不足够。
UsePreviousGroup=no
; 不能用 yes。实测（Inno 6.7，最小脚本复现）：程序组页被禁用时，Inno 直接采用
; DefaultGroupName，命令行 /GROUP= 形同虚设；于是 /DIR=<临时目录> 的验收安装
; 也写进真实用户的 Jarvis 组，卸载时整组被删（用户看到「开始菜单没了」）。
; 改成「页存在但永远跳过」（见 [Code] 里的 ShouldSkipPage）：真实安装的向导
; 与以前一样不出现该页，同时 /GROUP= 能生效，验收安装落在独立组里。
DisableProgramGroupPage=no
DisableWelcomePage=no
; 开始菜单 opt-out（第五十六批 C）：AllowNoIcons=yes 使 /NOICONS
; 可关开始菜单组；zip PS1 -NoStartMenuShortcut 与 NSI /NOSTARTMENU
; 同口径（含删旧顶层/组链、空组才删），换面覆盖不重建已取消项。
AllowNoIcons=yes
OutputDir={#SetupOutputDir}
OutputBaseFilename=Jarvis-Setup-{#AppVersion}
Compression=lzma2/normal
SolidCompression=yes
WizardStyle=modern
; x64compatible：x64 Windows 与 ARM64 Windows 11（后者通过 x64 模拟）都允许。
; 写 x64 会被 Inno 6.3+ 当作已弃用的 x64os，把本可运行的 ARM64 机器拒之门外。
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Node 24 与 Python 3.12 要求 Windows 10 / Server 2016（build 10240）起；
; 与 Install-Jarvis.ps1 Assert-SupportedEnvironment 同口径（第二十八批 C）。
MinVersion=10.0.10240
; 卸载显示名三面统一（第八十一批 C）：此前本面只写 AppName 无
; 版本号、NSI 面写「Jarvis 版本号」无品牌后缀，同一产品在应用
; 和功能里两个名字；统一为 AppVerName 式「Jarvis · 贾维斯
; 版本号」，NSI 面自写该值，旧登记由 PS1/ISS 换面覆盖同目录
; 同步回填（63C 同段），zip 面无卸载器不新建入口。
UninstallDisplayName={#AppName} {#AppVersion}
; 卸载列表里的图标也必须是我们自己的，否则会显示为默认空白图标。
UninstallDisplayIcon={app}\assets\jarvis.ico
; 安装前展示的中文说明：自签名与不自动导入信任、不含模型、数据保留策略。
InfoBeforeFile=assets\BEFORE-INSTALL.txt
; 图标由构建脚本从前端 PNG 自动转换；缺失时退回默认图标。
#if FileExists("assets\jarvis.ico")
SetupIconFile=assets\jarvis.ico
#endif
CloseApplications=yes
RestartApplications=no
SetupLogging=yes
; 产品界面是中文，安装/卸载主体文案也必须中文，默认不弹语言选择。
ShowLanguageDialog=no
; 升级信任配置（公钥/清单地址）与备份根都要写进 HKCU\Environment，写完必须
; 广播环境变更，否则已在运行的 Explorer 不会刷新环境块，新启动的进程
; （含开始菜单拉起的托盘壳）拿不到刚写入的值，等于白写。
ChangesEnvironment=yes

[VersionInfo]
; 安装包 exe 自身的版本资源。不设时资源管理器里「文件版本/版权/原始文件名」
; 全是空白，审计与用户排障都无法确认拿到的是哪一版。
; VersionInfoVersion 接受 1~4 段纯数字，直接取版本号；
; 不能在末尾无条件补 .0：四段版本（如 0.1.2.1）会变成非法的五段。
VersionInfoVersion={#AppVersion}
VersionInfoCompany={#AppPublisher}
VersionInfoDescription={#AppName} 安装程序
VersionInfoCopyright=Copyright (C) 2026 {#AppPublisher}
VersionInfoProductName={#AppName}
VersionInfoProductVersion={#AppVersion}
VersionInfoOriginalFileName=Jarvis-Setup-{#AppVersion}.exe
; 安装器本体身份三面统一（第八十九批 C）：版本资源此前两面各写各的
; （本面 Jarvis · 贾维斯/安装程序/Copyright (C) 2026，NSI 面 Jarvis/
; 安装器/裸公司名且无 OriginalFilename），两面都缺 InternalName；
; 资源管理器属性/SmartScreen/清单工具按下载面看到两个产品。本面补
; InternalName，NSI 面对齐 ProductName/FileDescription/LegalCopyright
; 并补 OriginalFilename（其自身 OutFile 名）/InternalName，zip PS1
; 横幅与 NSI 窗口标题同统一产品名。
VersionInfoInternalName=Jarvis-Setup

[Languages]
Name: "chinesesimplified"; MessagesFile: "ChineseSimplified.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
; checkedonce：首次安装默认勾选，之后记住用户的选择。
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加任务："; Flags: checkedonce
Name: "launchnow"; Description: "安装完成后立即启动贾维斯"; GroupDescription: "附加任务："; Flags: checkedonce

[Files]
; 合规材料与程序一起安装、一起卸载：许可义务在分发环节已经履行（安装包内带全
; licenses\、THIRD-PARTY-NOTICES.txt、sbom-cyclonedx.json 与 LICENSE，发布页
; 与仓库长期公开源码获取途径）。卸载是用户明确要求移除软件本身，因此不再用
; uninsneveruninstall 把这些文件钉在磁盘上。
; 下方的递归条目必须用 Excludes 排除这些同名文件，否则同一目标会被装两遍
; （Inno 报重复文件）。
; ISPP 的 #if 表达式里不能写 {#PayloadDir}（插入符只在脚本体里展开，预处理器
; 表达式会拿到字面量而恒为 false）；这里直接用 PayloadDir 变量。
#if FileExists(AddBackslash(PayloadDir) + "LICENSE")
Source: "{#PayloadDir}\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
#endif
Source: "{#PayloadDir}\THIRD-PARTY-NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion
#if FileExists(AddBackslash(PayloadDir) + "sbom-cyclonedx.json")
Source: "{#PayloadDir}\sbom-cyclonedx.json"; DestDir: "{app}"; Flags: ignoreversion
#endif
Source: "{#PayloadDir}\licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion recursesubdirs createallsubdirs
; Excludes 里的前导反斜杠表示「只匹配 Source 根目录」：不带它时
; `licenses\*` 会递归匹配任意层级的 licenses 目录，把 runtime 下
; `*.dist-info\licenses\*`（lxml/aiohttp 等 109 个许可证全文）一并排除；
; 同理裸文件名 `LICENSE` 会匹配任意层级同名文件，把 dist-info 里的
; LICENSE 全删掉。实测：`\licenses\*` + `\LICENSE` 只排根级，嵌套仍入包。
Source: "{#PayloadDir}\*"; DestDir: "{app}"; Excludes: "\licenses\*,\LICENSE,\THIRD-PARTY-NOTICES.txt,\sbom-cyclonedx.json"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "assets\BEFORE-INSTALL.txt"; DestDir: "{app}"; Flags: ignoreversion
; 签名公钥证书随包落盘，但安装绝不自动/静默导入 Trusted Root
; （2026-12-15 政策）：导入只能由用户主动运行独立测试证书工具，
; 工具先显示主体/用途/有效期/SHA-256 指纹，明确确认后才写当前用户存储。
; 包内只有公钥 .cer，签名私钥永不进安装包。
Source: "signing\Jarvis-CodeSigning.cer"; DestDir: "{app}\signing"; Flags: ignoreversion
Source: "signing\trust-jarvis-signing.ps1"; DestDir: "{app}\signing"; Flags: ignoreversion
Source: "signing\信任签名证书.cmd"; DestDir: "{app}\signing"; Flags: ignoreversion
Source: "signing\移除测试证书.cmd"; DestDir: "{app}\signing"; Flags: ignoreversion

[InstallDelete]
; 清根失败三面告知（第一百一十二批 C）：本面走 [InstallDelete] 原生段；
; NSI 清根删后逐项复核残留汇总警告继续，zip PS1 Remove-Item 在 Stop
; 下删失败抛错中止，三面同口径不静默混跑。
; 覆盖升级只复制新清单里的文件，**不会删除**旧版留下、新版已排除的文件。
; 不在这里清掉就会出现「打包已经排除了，升级后程序目录里还留着」——
; config/production.yaml 就是这么被带回来的。完整的逐项清理由
; scripts/purge_installed_config.py 按同一份排除清单执行（见 [Run]），
; 这里先把已知的静态配置项兜底删掉，即使脚本执行失败也不会残留。
Type: files; Name: "{app}\config\production.yaml"
Type: files; Name: "{app}\config\docker.env"
Type: files; Name: "{app}\config\*.lock"
Type: filesandordirs; Name: "{app}\config\production"
Type: filesandordirs; Name: "{app}\config\external_anchor"
; 驾驶舱前端是 Vite 哈希产物（console\assets\index-<hash>.js|css）。覆盖升级时
; [Files] 只会写入新清单里的文件，旧哈希文件不会自动消失：磁盘上新旧 index-*.js
; 并存，一旦浏览器/缓存/回滚路径命中旧文件就会白屏或跑旧版界面。
; 这里在复制新文件前整目录清空 {app}\console\assets —— 只清程序目录里的前端
; 构建产物；用户数据目录是 {code:GetDataDir}（与 {app} 分离），不在此范围内。
Type: filesandordirs; Name: "{app}\console\assets"
; ui2 工作台同理：整树随包分发，覆盖升级前整目录清空，避免新版已删除的
; rig/图标/sw.js 等旧文件残留被根入口或 Service Worker 命中。程序目录内
; 无用户数据（数据在 {code:GetDataDir}），清空安全。
Type: filesandordirs; Name: "{app}\ui2-workbench"
; 双引擎三根同理（第二十批 C）：sidecar 源码集、Go 引擎二进制、
; 钉版 Node 运行时都是组装门精确集，覆盖升级前整根清空，避免新版
; 已删除的旧 TS 核心/旧二进制残留与新版混跑（程序目录无用户数据）。
Type: filesandordirs; Name: "{app}\sidecar"
Type: filesandordirs; Name: "{app}\go-engine"
Type: filesandordirs; Name: "{app}\runtime-node"
Type: filesandordirs; Name: "{app}\runtime-restic"
; 开始菜单组是**固定名字**：上一次安装（包括用 /DIR= 指向临时目录的验收安装）
; 留下的快捷方式会原样指向旧目录，点开始菜单就拉起另一份副本、另一个数据目录。
; 安装/升级前整组清掉，随后由 [Icons] 按当前 {app} 重新创建。
; 组链清旧失败三面告知（第一百一十六批 C）：本面整组清为 Inno
; 原生、失败显性不静默报成功；zip PS1 建组前逐链清已知集与
; opt-out 空组目录删此前裸 Remove-Item，链被锁/目录被占用时
; 抛错中止整装（NSI 面收尾非零报整装失败），而程序已全部装
; 好。PS1 改删后复核收集残留汇总警告继续，NSI 经收尾 PS1 同
; 口径，三面同口径：清旧失败只警告点名残留、不判整装失败。
Type: filesandordirs; Name: "{group}"

[Dirs]
; 数据目录由安装器创建，但卸载器永不删除（删除只在 [Code] 里二次确认后按 marker 执行）。
; 目录由 [Code] 解析：默认 D:\JarvisData，D 盘不可用或老安装时按实际位置。
Name: "{code:GetDataDir}"; Flags: uninsneveruninstall
Name: "{code:GetDataDir}\config"; Flags: uninsneveruninstall
Name: "{code:GetDataDir}\workspace"; Flags: uninsneveruninstall
Name: "{code:GetDataDir}\data"; Flags: uninsneveruninstall
Name: "{code:GetDataDir}\logs"; Flags: uninsneveruninstall
; 备份根由安装器显式下发（默认取数据目录所在盘 + \JarvisBackups），
; 不占系统盘、也不允许升级器静默退回数据目录。卸载永不删除已有备份。
Name: "{code:GetBackupRoot}"; Flags: uninsneveruninstall

; 开箱自动升级的信任锚。客户端只认两样东西即可自举：Ed25519 公钥
; （JARVIS_UPGRADE_PUBLIC_KEY，base64）与清单地址（JARVIS_UPGRADE_MANIFEST_URL）。
; 清单自带 manifest_signature + 单调 sequence，因此同一份配置可跨版本一直用，
; 不再需要每次发布下发清单哈希（JARVIS_UPGRADE_MANIFEST_SHA256 已降级为可选
; 首次引导）。取值由构建脚本参数 -UpgradePublicKey / -UpgradeManifestUrl 注入；
; 没有注入时这两项被预处理剔除且 ssPostInstall 清陈旧值（第五十七批 C），
; 安装后 source_configured=false、检查更新如实
; 返回 409——绝不写一个必然过期的占位值。
; 备份根（JARVIS_UPGRADE_BACKUP_ROOT）始终下发：装完不需要用户手工设任何环境变量。
; 卸载时只删这几个值（uninsdeletevalue），不动用户其它环境变量。
[Registry]
Root: HKCU; Subkey: "Environment"; ValueType: string; ValueName: "JARVIS_UPGRADE_BACKUP_ROOT"; ValueData: "{code:GetBackupRoot}"; Flags: uninsdeletevalue
#ifdef UpgradePublicKey
Root: HKCU; Subkey: "Environment"; ValueType: string; ValueName: "JARVIS_UPGRADE_PUBLIC_KEY"; ValueData: "{#UpgradePublicKey}"; Flags: uninsdeletevalue
#endif
#ifdef UpgradeManifestUrl
Root: HKCU; Subkey: "Environment"; ValueType: string; ValueName: "JARVIS_UPGRADE_MANIFEST_URL"; ValueData: "{#UpgradeManifestUrl}"; Flags: uninsdeletevalue
#endif

[Icons]
; 快捷方式创建失败三面告知（第一百一十四批 C）：本面 [Icons]
; 原生创建、失败显性不静默报成功；zip PS1 逐链 try+保存后
; 复核、失败收集汇总警告继续不阻断（此前 Save() 抛错中止
; 整装、NSI 面收尾 Abort），NSI 经收尾 PS1 同口径，三面同
; 口径：入口缺失警告点名、程序装好不因建链失败报整装失败。
; 正常入口一律接「托盘壳」（scripts\jarvis_desktop.py app）：
;   * 用 runtime\pythonw.exe，无控制台黑窗口；
;   * 点关闭按钮 = 最小化到托盘，网关继续运行；
;   * 托盘菜单可打开控制台 / 停止服务 / 退出，退出前会优雅收尾。
; 之前指向 launch_installed.py，只有进程没有托盘，关掉窗口服务就停——
; 这是用户报「双击后打开登录不进去 / 关窗就断」的近因之一。
; 首启向导已由 jarvis_desktop.py 在拉起网关前完成（没有账号不会硬启动）。
; Jarvis.bat 只保留为 --console 排障入口，不作为快捷方式目标。
; 三处入口统一引用安装目录里的 jarvis.ico。
; 快捷方式元数据三面一致（第九十批 C）：每条 [Icons] 链都带
; WorkingDir/IconFilename/Comment，同 zip PS1 建链（NSI 面走
; PS1 -SkipCopy 收尾同集）；此前使用说明/许可证/证书工具链
; 缺图标显通用图标、桌面/卸载链无提示文字，与另两面不一致。
Name: "{group}\{#AppName}"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\scripts\jarvis_desktop.py"" app"; WorkingDir: "{app}"; IconFilename: "{app}\assets\jarvis.ico"; Comment: "启动贾维斯（关窗后驻留托盘，服务继续运行）"
; 开始菜单顶层链三面一致（第九十一批 C）：zip PS1 建 Programs 顶层
; Jarvis.lnk（NSI 面走 PS1 收尾同建），本面此前只建组链+桌面链，
; 同一产品经本面安装开始菜单顶层无入口。本面其余各处早已认这条链
; （[UninstallDelete] 双位置删、/NOICONS opt-out 扫删），只缺创建。
; Check 守卫保两条既有口径：/NOICONS 不建；/GROUP=<他名> 验收安装
; 不碰真实顶层链（组链靠 {group} 天然隔离，顶层链须显式守组名）。
Name: "{autoprograms}\Jarvis"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\scripts\jarvis_desktop.py"" app"; WorkingDir: "{app}"; IconFilename: "{app}\assets\jarvis.ico"; Comment: "启动贾维斯（关窗后驻留托盘，服务继续运行）"; Check: StartMenuTopLinkWanted
Name: "{group}\使用说明"; Filename: "{app}\START-HERE.txt"; WorkingDir: "{app}"; IconFilename: "{app}\assets\jarvis.ico"; Comment: "首次使用说明"
; 离线合规入口：不联网也能看许可证全文与声明。打开程序根目录——licenses\、
; THIRD-PARTY-NOTICES.txt、sbom-cyclonedx.json 与 LICENSE 都在这一层。
Name: "{group}\许可证与合规材料（离线）"; Filename: "{sys}\explorer.exe"; Parameters: """{app}"""; WorkingDir: "{app}"; IconFilename: "{app}\assets\jarvis.ico"; Comment: "断网查看 licenses\（19 项全文）、THIRD-PARTY-NOTICES.txt、sbom-cyclonedx.json 与 LICENSE"
; 离线诊断入口：不启动网关也能出包，服务起不来时用户可直接双击。
Name: "{group}\收集诊断信息（离线）"; Filename: "{app}\scripts\collect_diagnostics.bat"; WorkingDir: "{app}"; IconFilename: "{app}\assets\jarvis.ico"; Comment: "服务未启动也能采集脱敏诊断包到桌面"
; 手机访问：0.1.2 不提供 8090 配对中继（/__relay/pair 无失败限速，6 位码在
; 10 分钟有效期内可被穷举），因此不再安装任何手机访问快捷方式。手机端本版
; 只走桌面壳里的「允许手机访问」开关（直连 0.0.0.0，登录自带 5 次/300 秒锁定）。
Name: "{group}\测试证书工具（安装信任）"; Filename: "{app}\signing\信任签名证书.cmd"; WorkingDir: "{app}\signing"; IconFilename: "{app}\assets\jarvis.ico"; Comment: "内部验证版自签名证书：查看指纹并确认后导入当前用户存储"
Name: "{group}\测试证书工具（移除信任）"; Filename: "{app}\signing\移除测试证书.cmd"; WorkingDir: "{app}\signing"; IconFilename: "{app}\assets\jarvis.ico"; Comment: "只移除测试证书工具自己装入的证书，不动此前已存在的同一证书"
Name: "{group}\卸载 {#AppName}"; Filename: "{uninstallexe}"; WorkingDir: "{app}"; IconFilename: "{app}\assets\jarvis.ico"; Comment: "卸载贾维斯"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\scripts\jarvis_desktop.py"" app"; WorkingDir: "{app}"; IconFilename: "{app}\assets\jarvis.ico"; Comment: "启动贾维斯（关窗后驻留托盘，服务继续运行）"; Tasks: desktopicon

[Run]
; 装后自动启动失败三面告知（第一百一十五批 C）：本面 postinstall
; nowait 启动不以成败判安装；zip PS1 此前裸 Start-Process 在完成
; 横幅后抛错非零退出（NSI 面收尾 Abort 报整装失败），而程序已全
; 部装好。PS1 改 try 包裹、失败警告点名程序已装好+手动启动入口、
; 警告继续成功退出，NSI 经收尾 PS1 同口径，三面同口径。
; 证书政策（2026-12-15）：安装不导入任何信任存储、不静默写 Trusted Root。
; 需要信任内部测试证书时，用户主动运行开始菜单「测试证书工具（安装信任）」，
; 工具显示主体/用途/有效期/SHA-256 指纹并经明确确认后才导入当前用户存储。
; 首次双击 Setup 的 SmartScreen/未知发布者提示发生在安装前，属自签名预期行为。
Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\scripts\jarvis_desktop.py"" app"; WorkingDir: "{app}"; Description: "立即启动贾维斯（首次启动会进入向导）"; Flags: postinstall nowait skipifsilent; Tasks: launchnow; Check: InstallVerifyPassed
; 覆盖升级残留清理不在 [Run] 裸跑（第一百零三批 C）：[Run] 忽略
; 退出码，清理失败（旧 config/剪枝残留被锁）会静默报安装成功；
; 改由 [Code] ssPostInstall 核对通过后 Exec 并校验退出码，失败
; 显性警告不阻断安装，同 zip PS1 与 NSI 经收尾 PS1 的口径。

[UninstallDelete]
; 旧便携版在程序目录里留下的运行目录：安装版已在首次启动时搬走内容，
; 卸载时只清理「已经空了」的目录，不动任何文件（避免破坏数据）。
Type: dirifempty; Name: "{app}\logs"
Type: dirifempty; Name: "{app}\data"
Type: dirifempty; Name: "{app}\plugins"
; 安装时由 [Code] 写下的数据目录 marker（不在安装清单里，卸载器不会自动删）。
Type: files; Name: "{app}\data-dir.txt"
Type: files; Name: "{app}\install-info.json"
; 卸载器本体写失败三面告知（第一百一十三批 C）：本面卸载器由
; Inno 原生写、失败不静默报成功；NSI 面 WriteUninstaller 写后
; 查错误标志+复核在位警告继续，zip PS1 只在卸载器实存时建
; 卸载链/写静默串，三面同口径。
; NSI 面卸载器本体（第六十批 C）：NSI 装后 ISS 同目录覆盖再卸载，
; [Code] 已按同目录守卫删 NSI 卸载注册表入口，但 Uninstall-Jarvis.exe
; 不在 ISS 安装清单内，不在此显式删就会留孤儿卸载器指向已删程序树
; （其自身护栏因标志文件已删只会中止）。NSI 卸载 RMDir /r 整树删，
; ISS unins000.exe/.dat 同样不残留；zip 面无自有卸载器、删整目录。
Type: files; Name: "{app}\Uninstall-Jarvis.exe"
; PS1 面建的顶层快捷方式（第三十三批 C）：桌面 + 开始菜单顶层
; Jarvis.lnk 不在 ISS [Icons] 清单内（桌面链仅 desktopicon 任务
; 勾选时由 ISS 建），PS1 装后 ISS 覆盖升级再卸载会留孤儿链指向
; 已删程序树；与 NSI 卸载同集删除。桌面另删 ISS 自有 AppName 名
; 「Jarvis · 贾维斯.lnk」（第五十九批 C）：desktopicon 未勾选的
; 覆盖装再卸载时 [Icons] 清单无此链，上次勾选建的会留孤儿。
Type: files; Name: "{autodesktop}\Jarvis.lnk"
Type: files; Name: "{autodesktop}\Jarvis · 贾维斯.lnk"
Type: files; Name: "{userprograms}\Jarvis.lnk"
; PS1/NSI 面已知开始菜单组快捷方式逐个删（第三十四批 C，同 NSI
; 卸载同集）：ISS 清单只删自己 [Icons] 建的组链，无组安装覆盖
; PS1 装后卸载会留孤儿组链指向已删程序树；不整组递归删，用户
; 自加件保留，组目录空了才删。
Type: files; Name: "{userprograms}\Jarvis\Jarvis.lnk"
Type: files; Name: "{userprograms}\Jarvis\使用说明.lnk"
Type: files; Name: "{userprograms}\Jarvis\许可证与合规材料（离线）.lnk"
Type: files; Name: "{userprograms}\Jarvis\收集诊断信息（离线）.lnk"
Type: files; Name: "{userprograms}\Jarvis\测试证书工具（安装信任）.lnk"
Type: files; Name: "{userprograms}\Jarvis\测试证书工具（移除信任）.lnk"
Type: files; Name: "{userprograms}\Jarvis\卸载 Jarvis.lnk"
; ISS 自有组链 AppName 两名同集删（第五十九批 C）：无组覆盖装
; 后卸载时清单不含上次建的组链，不逐个删即留孤儿；组目录仍
; 空才删，不递归清用户自加件。
Type: files; Name: "{userprograms}\Jarvis\Jarvis · 贾维斯.lnk"
Type: files; Name: "{userprograms}\Jarvis\卸载 Jarvis · 贾维斯.lnk"
; 空组目录删失败三面告知（第一百一十八批 C）：dirifempty 失败
; Inno 只记日志，usPostUninstall 已知链复核后双位置空组目录
; 再删一次、仍在且仍空进残留清单点名告知（同 NSI 卸载宏空
; 组复核与 zip 手动卸载指引）。
Type: dirifempty; Name: "{userprograms}\Jarvis"
; 已知链双位置同删（第七十批 C）：[Icons] 的 {group}/{autodesktop}
; 随安装模式落公共 Programs/Public 桌面（全机）或用户文件夹
; （单用户），PS1/NSI 收尾链恒在用户位置——上集只删
; {autodesktop}（随本卸载器模式）+ {userprograms}，全机装后单
; 用户覆盖卸载（或反之）时另一位置的桌面/组链全成孤儿指向已删
; 程序树。已知链名在用户+公共双位置同删，组目录仍空才删、
; 不递归，用户自加件保留；单用户卸载删公共位置无权限时 Inno
; 只记日志不阻断卸载。
Type: files; Name: "{userdesktop}\Jarvis.lnk"
Type: files; Name: "{userdesktop}\Jarvis · 贾维斯.lnk"
Type: files; Name: "{commondesktop}\Jarvis.lnk"
Type: files; Name: "{commondesktop}\Jarvis · 贾维斯.lnk"
Type: files; Name: "{commonprograms}\Jarvis.lnk"
Type: files; Name: "{commonprograms}\Jarvis\Jarvis.lnk"
Type: files; Name: "{commonprograms}\Jarvis\使用说明.lnk"
Type: files; Name: "{commonprograms}\Jarvis\许可证与合规材料（离线）.lnk"
Type: files; Name: "{commonprograms}\Jarvis\收集诊断信息（离线）.lnk"
Type: files; Name: "{commonprograms}\Jarvis\测试证书工具（安装信任）.lnk"
Type: files; Name: "{commonprograms}\Jarvis\测试证书工具（移除信任）.lnk"
Type: files; Name: "{commonprograms}\Jarvis\卸载 Jarvis.lnk"
Type: files; Name: "{commonprograms}\Jarvis\Jarvis · 贾维斯.lnk"
Type: files; Name: "{commonprograms}\Jarvis\卸载 Jarvis · 贾维斯.lnk"
Type: dirifempty; Name: "{commonprograms}\Jarvis"
; ── 卸载不留「能直接登录的残迹」（无条件的运行痕迹，不问用户）──────────────
; run\instance.json 含进程 pid 与地址；config\current_url.txt 记录本次控制台地址；
; .jarvis-startup-probe-* 是启动探针临时文件；bootstrap.log 可能含异常堆栈与
; 路径；desktop.json 记录上次选中的数据目录。留着它们等于把「上次怎么登录、
; 数据在哪」写在磁盘上，卸载后照原样点两下就能连回账号。
Type: files; Name: "{app}\run\instance.json"
Type: files; Name: "{app}\bootstrap.log"
; bootstrap.log 轮转族同删（第六十八批 C）：兜底日志由
; RotatingTextWriter(backupCount=2) 写，轮转留 .1/.2、写锁留
; .lock、轮转中强杀留 .rolltmp-*，只删本体等于把含堆栈/路径的
; 轮转件留盘、程序目录也删不空。NSI 整树删、zip 删整目录无此漏。
Type: files; Name: "{app}\bootstrap.log.1"
Type: files; Name: "{app}\bootstrap.log.2"
Type: files; Name: "{app}\bootstrap.log.lock"
Type: files; Name: "{app}\bootstrap.log.rolltmp-*"
Type: files; Name: "{app}\安装位置说明.txt"
Type: files; Name: "{app}\.jarvis-startup-probe-*"
; ── 应用目录里的自有内容：合规材料与运行锁 ──────────────────────────────
; 0.1.2 及更早把这些文件钉成 uninsneveruninstall，升级用户的卸载日志里仍会
; 保留条目，所以这里显式列出；[Code] 在 usUninstall 里先删一遍并把被占用项
; 记进残留清单，确保删不掉也不会让卸载失败退出非 0。
Type: filesandordirs; Name: "{app}\licenses"
Type: files; Name: "{app}\LICENSE"
Type: files; Name: "{app}\THIRD-PARTY-NOTICES.txt"
Type: files; Name: "{app}\sbom-cyclonedx.json"
Type: files; Name: "{app}\run\instance.lock"
Type: dirifempty; Name: "{app}\run"
; 双引擎三根整根删（第二十一批 C）：卸载器只删安装清单内的文件，
; sidecar/go-engine/runtime-node 里运行期产生的多余件（缓存/旧件）
; 不在清单内，不显式整根删就会卸载后残留 node.exe 同目录多余
; 二进制与旧 TS 核心。程序目录无用户数据（数据在数据目录）。
Type: filesandordirs; Name: "{app}\sidecar"
Type: filesandordirs; Name: "{app}\go-engine"
Type: filesandordirs; Name: "{app}\runtime-node"
Type: filesandordirs; Name: "{app}\runtime-restic"
; 数据目录里的运行痕迹改由 [Code] 按「实例归属」清理，这里不再写死路径：
;   * {code:GetDataDir} 在卸载阶段拿不到安装期解析结果（ResolvedDataDir 为空），
;     写成常量实际是空路径，一条也删不到；
;   * 写死 {#LegacyDataDir} 与 {localappdata}\Jarvis\... 会越界：实测卸载 D 盘
;     测试副本时，把 C 盘另一份实例数据目录里的 13 个文件删掉了。
; 归属判定与清理见 InitializeUninstall / CurUninstallStepChanged。

[UninstallRun]
; 顺序必须是：先停进程 → 再关自启 → 最后清缓存/删文件。托盘或网关还在跑时，
; runtime\pythonw.exe / python.exe 被占用，文件删不掉，表现就是「卸载完成但
; 服务还在后台跑」。stop 是幂等命令，没有进程时立即返回；内部有 --timeout
; （默认 10s），超时强杀，因此 /SILENT 与交互模式都不会挂住。
Filename: "{app}\runtime\python.exe"; Parameters: "-m src.desktop stop --root ""{app}"" --timeout 10"; WorkingDir: "{app}"; Flags: runhidden waituntilterminated; RunOnceId: "StopJarvis"
; 自启项必须走产品自己的幂等入口（src/desktop/autostart.py:disable），
; 与设置页/CLI 共用同一实现；不在这里手写注册表删键。
Filename: "{app}\runtime\python.exe"; Parameters: "-m src.desktop autostart disable --root ""{app}"""; WorkingDir: "{app}"; Flags: runhidden waituntilterminated; RunOnceId: "DisableAutostart"
; 运行期生成的字节码缓存不在安装清单内，卸载前先递归清掉，
; 否则 runtime/ 下会残留大量 .pyc。runhidden + waituntilterminated 保证
; 清理完成后再进入文件删除阶段。
; 用随包 python 而不是 PowerShell：'...' 字面量遇到路径里的单引号（O'Brien）
; 会提前闭合，& ^ ( ) 也有各自的转义规则；CreateProcess 直传 argv 最安全。
Filename: "{app}\runtime\python.exe"; Parameters: """{app}\scripts\purge_pycache.py"" --root ""{app}"""; Flags: runhidden waituntilterminated; RunOnceId: "PurgePycache"
; 卸载只移除测试证书工具自己装入的证书：工具按所有权记录删除，
; 此前已存在的同一证书（preExisting）绝不删除；无记录时什么都不删。
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\signing\trust-jarvis-signing.ps1"" -Action Remove -Yes"; WorkingDir: "{app}\signing"; Flags: runhidden waituntilterminated; RunOnceId: "RemoveOwnedTestCert"

[Code]
const
  { 安装实际占用约 200 MB，留出解压与日志余量后按 400 MB 预检。 }
  NEEDED_MB = 400;
  { 数据目录所在盘的剩余空间：首启要建库、写日志与审计链，留 100 MB 兜底。
     只查程序盘会在「数据目录选到另一个快满的盘」时安装成功、首启才失败。 }
  NEEDED_DATA_MB = 100;
  { Windows 单条路径上限（含文件名）为 260，257 之后已无安全余量。 }
  MAX_PATH_LIMIT = 259;
  { 安装包内最深相对路径长度，由构建脚本实测注入（见文件头 #define）。 }
  MAX_PAYLOAD_REL = {#MaxPayloadPathLen};
  { 数据目录里最深的运行期相对路径（data\observability\alerts.jsonl 等）长度。
     数据目录不参与安装复制，但首次启动就会在这些位置建文件；它同样受 Windows
     260 字符上限约束，所以安装前必须一起预检（实测 255 字符的数据目录在
     mkdir config 时就报 WinError 206）。 }
  DATA_REL_MAX = 30;
  { 安装/升级互斥：名字固定到产品 AppId，Global\ 覆盖全机全会话；普通用户拿不到
    Global 对象权限时退回 Local\（覆盖同会话重复双击，也就是真实并发来源）。 }
  SETUP_MUTEX_GLOBAL = 'Global\JarvisSetup-{#AppIdGuid}';
  SETUP_MUTEX_LOCAL = 'Local\JarvisSetup-{#AppIdGuid}';
  DUPLICATE_SETUP_MSG = '另一个安装/升级/卸载正在进行，请稍候。';
  ERROR_ALREADY_EXISTS = 183;

var
  SetupMutexHandle: THandle;
  { 互斥取得失败专属文案（第一百二十批 C）：重复实例与创建
    失败是两回事，调用方按此文案告知，不混用重复文案。 }
  SetupMutexErrorMsg: String;
  PrevInstallDir: String;
  HasPrevInstall: Boolean;
  ResolvedAppDir: String;
  ResolvedDataDir: String;
  ProgramFallback: Boolean;
  DataFallback: Boolean;
  UninstallDataDir: String;
  { 数据目录是否确属当前卸载的这份副本；False 时任何数据目录清理都不做。 }
  UninstallDataDirOwned: Boolean;
  { 卸载时删不掉的应用自有文件/目录（被占用、权限不足等），换行分隔；
    usPostUninstall 只写日志并在交互模式下告知，绝不让卸载失败退出。 }
  UninstallResidue: String;
  { 卸载时删不掉的注册表登记（第一百零七批 C，106C 遗留镜像）：
    原生 HKCU/HKLM 与旧 32 位视图的跨面登记、双 hive _is1 卸载键、
    自启 Run 值此前删除返回值全丢弃，注册表 ACL/策略拒绝时应用和
    功能留孤儿入口、自启每次登录报错而卸载报成功（自启还无条件
    日志称已清理）。只跟踪哨兵删除（刚读到指向本目录的键/值），
    Version/DataDir 可能本就不存在不跟踪免误报；usPostUninstall
    汇总告知一次（静默只记日志），绝不让卸载失败退出。 }
  UninstallRegResidue: String;
  { 数据目录选择页：默认值来自 ResolvedDataDir；D 盘不可用或原目录不可写时
    为空，用户必须自己选一个可写目录才能继续（不静默回退 C 盘）。 }
  DataDirPage: TInputDirWizardPage;
  NeedDataDirChoice: Boolean;
  DataDirProblem: String;
  { 整机没有任何可用的非系统盘（只有 C 盘）时为 True：数据与备份都放在
    %LOCALAPPDATA%\Jarvis 下并继续安装，而不是拒绝安装。 }
  NoNonSystemDrive: Boolean;
  { 数据目录页的「沿用了旧账号」提示只弹一次，别每点一次下一步就弹。 }
  ReuseNoticeShown: Boolean;
  { 装后必备文件/哈希核对失败（第六十五批 C）：置位后
    GetCustomSetupExitCode 返回非零、postinstall 拉起被
    Check: InstallVerifyPassed 挡住，静默部署不再报成功。 }
  InstallVerifyFailed: Boolean;
  { 跨面卸载项回填写失败（第一百零五批 C，同 zip PS1 catch 警告
    继续口径）：63C 回填（NSI 卸载项 + 两蜂巢 _is1，含降级守卫
    fallback 所读 DisplayVersion）此前 58 写返回值全丢弃，注册表
    ACL/策略拒绝时应用和功能显旧版、降级守卫读陈旧版号而安装报
    成功。TrackBackfillRegWrite 逐写跟踪，ssPostInstall 汇总警告
    一次不阻断。 }
  BackfillRegWriteFailed: Boolean;
  { 旧 32 位视图登记清理删除失败（第一百零六批 C，同 zip PS1
    catch 警告继续口径）：77C 安装期清同目录旧卸载项与 HKLM
    LIUHAO 登记此前删除返回值全丢弃，注册表 ACL/策略拒绝时
    应用和功能留重复旧入口而安装报成功。只跟踪两哨兵删除
    （刚读到 InstallLocation 的卸载键、刚读到 InstallDir 值），
    Version/DataDir 可能本就不存在、删不存在的值返 False 会
    误报；同键 ACL 拒绝时哨兵必先失败。ssPostInstall 汇总
    警告一次不阻断。 }
  LegacyRegDeleteFailed: Boolean;
  { 旧升级信任锚清除失败（第一百零八批 C，同 zip PS1 删后回读
    警告继续口径）：57C 未注入/半注入覆盖时 ssPostInstall 删
    HKCU\Environment 旧公钥/旧清单地址此前返回值全丢弃，注册
    表 ACL/策略拒绝时旧信任锚继续生效、自动升级仍指向旧渠道
    而安装报成功。只跟踪删前存在的值（首装缺值删返 False 会
    误报）；ssPostInstall 汇总警告一次不阻断。 }
  TrustAnchorDeleteFailed: Boolean;
  { 安装时旧快捷方式删除失败（第一百零九批 C，同 zip PS1 删后
    复核收集残留警告口径）：58C/70C/94C opt-out 与 93C/94C
    单名/单位置去重删的已知链此前 DeleteFile 返回值全丢弃，
    链被锁或公共位置无权限时用户明确取消的快捷方式（或重复
    旧链）仍残留而安装报成功。只跟踪删前存在的链（首装缺链
    删返 False 会误报）；ssPostInstall 汇总警告一次不阻断。 }
  StaleLinkDeleteFailed: Boolean;

{ 卸载键名。AppId 含花括号，而 Pascal 里花括号是注释，所以用 Chr 拼出来。
  花括号必须**左右成对**（123 与 125）：Inno 用 AppId 原样加 "_is1" 做键名。
  少写 125 会得到一个不存在的键路径，RegWriteStringValue 静默失败——实测
  后果是卸载键里没有 DataDir，升级/卸载读不到用户选的数据目录。 }
function UninstallKeyPath: String;
begin
  Result := 'Software\Microsoft\Windows\CurrentVersion\Uninstall\' +
            Chr(123) + '{#AppIdGuid}' + Chr(125) + '_is1';
end;

{ D: 是否是固定盘且当前用户可写（可移动盘 U 盘/光盘/网络盘一律视为不可用）。 }
function GetDriveTypeW(lpRootPathName: String): Cardinal;
external 'GetDriveTypeW@kernel32.dll stdcall';

{ 并发安装互斥：两个 setup.exe 同时启动时，只有第一个能拿到命名互斥，第二个必须
  在写 HKCU 卸载键之前退出，避免同一个 AppId 的卸载键被两份安装同时改写。 }
function CreateMutexW(lpMutexAttributes: Cardinal; bInitialOwner: Cardinal;
  lpName: String): THandle;
external 'CreateMutexW@kernel32.dll stdcall';

function CloseHandle(hObject: THandle): Boolean;
external 'CloseHandle@kernel32.dll stdcall';

{ Inno 的 Code 没有内建 GetLastError，只能显式声明。紧跟在 CreateMutexW 之后调用，
  才能可靠读到 ERROR_ALREADY_EXISTS。 }
function GetLastError: Cardinal;
external 'GetLastError@kernel32.dll stdcall';

{ 拿到互斥返回 True（句柄保留到进程退出，由系统回收）；已存在返回 False。 }
function AcquireSetupMutex: Boolean;
var
  LastErr: Cardinal;
begin
  Result := True;
  SetupMutexHandle := CreateMutexW(0, 0, SETUP_MUTEX_GLOBAL);
  { 必须在任何其它 WinAPI（包括 Log 的写文件）之前取错误码，否则 ERROR_ALREADY_EXISTS 会被覆盖。 }
  LastErr := GetLastError;
  if SetupMutexHandle = 0 then
  begin
    SetupMutexHandle := CreateMutexW(0, 0, SETUP_MUTEX_LOCAL);
    LastErr := GetLastError;
    if SetupMutexHandle <> 0 then
      Log('SetupMutex: Global\ 不可用，改用本会话互斥 ' + SETUP_MUTEX_LOCAL);
  end;
  if SetupMutexHandle = 0 then
  begin
    { 互斥创建全失败 fail-closed（第一百二十批 C，同 zip PS1
      Enter-SetupMutex throw 中止零改动与 NSI 零句柄 Abort）：
      此前连 Local\ 都建不出来只记日志、无并发保护继续装/卸，
      与另一安装/卸载竞态清根/删树/写登记仍报成功。此时尚未
      改动任何文件，中止并点名告知（静默只记日志由调用方定）。 }
    SetupMutexErrorMsg := '无法取得安装互斥对象，安装/卸载已停止。' +
      '未改动任何文件；请稍候重试。';
    Log('SetupMutex: 互斥对象创建失败，本实例退出。');
    Result := False;
    Exit;
  end;
  if LastErr = ERROR_ALREADY_EXISTS then
  begin
    CloseHandle(SetupMutexHandle);
    SetupMutexHandle := 0;
    SetupMutexErrorMsg := DUPLICATE_SETUP_MSG;
    Result := False;
    Log('SetupMutex: 另一个安装/升级正在进行，本实例退出。');
  end
  else
    Log('SetupMutex: 已取得互斥 ' + SETUP_MUTEX_GLOBAL);
end;

function DDriveUsable: Boolean;
var
  Probe: String;
begin
  Result := False;
  if GetDriveTypeW('D:\') <> 3 then
    Exit;
  Probe := 'D:\' + '.jarvis-write-probe.tmp';
  if SaveStringToFile(Probe, 'probe', False) then
  begin
    DeleteFile(Probe);
    Result := True;
  end;
end;

{ 除系统盘之外，是否还有「可用的固定本地盘」。
  判定标准与 DDriveUsable 一致：必须是固定盘（U 盘 / 网络盘不算），且根目录
  能真实写入。只有整机确实没有这样的盘时，数据与备份才允许一起落在 C 盘并
  继续安装；只要还有别的固定盘，就仍按原规则要求把数据放到非系统盘。 }
function UsableNonSystemDriveExists: Boolean;
var
  Code: Integer;
  Drive: String;
  Probe: String;
begin
  Result := False;
  for Code := Ord('C') to Ord('Z') do
  begin
    Drive := Chr(Code) + ':\';
    if CompareText(ExtractFileDrive(Drive),
                   ExtractFileDrive(ExpandConstant('{sd}'))) = 0 then
      Continue;
    if GetDriveTypeW(Drive) <> 3 then
      Continue;
    Probe := Drive + '.jarvis-write-probe.tmp';
    if SaveStringToFile(Probe, 'probe', False) then
    begin
      DeleteFile(Probe);
      Result := True;
      Exit;
    end;
  end;
end;

{ 读程序目录下的 data-dir.txt，兼容三种真实写法的历史文件：
  * UTF-8 带 BOM（当前安装器与首启向导写的格式）；
  * UTF-8 无 BOM（部分手工/脚本写出的 marker）；
  * 系统 ANSI（0.1.0 及更早，中文系统即 GBK），以及带尾随换行/空白的写法。

  实现要点（Inno 6.7 实测）：
  * UTF8Decode 可用，能把带/不带 BOM 的 UTF-8 正确解成 Unicode；
  * 对 ANSI 字节 UTF8Decode 不抛异常，而是把非法序列解成 U+FFFD —— 因此用
    UTF8Encode 回写做一次往返校验：能原样还原才算 UTF-8，否则按系统 ANSI 用
    String(Raw) 还原；
  * Chr() 只接受字节（Chr($4E2D) 会被截断成 0x2D），不能手写 UTF-8 解码。
  读到就用它；读不到返回空，由调用方按「没有记录」处理，绝不猜。 }
function ReadDataDirMarker(const Path: String): String;
var
  Raw: AnsiString;
  Text: String;
  Reencoded: AnsiString;
  HasBom: Boolean;
begin
  Result := '';
  if not FileExists(Path) then
    Exit;
  if not LoadStringFromFile(Path, Raw) then
    Exit;
  if Length(Raw) = 0 then
    Exit;
  HasBom := (Length(Raw) >= 3) and
            (Ord(Raw[1]) = $EF) and (Ord(Raw[2]) = $BB) and (Ord(Raw[3]) = $BF);
  if HasBom then
  begin
    Text := UTF8Decode(Raw);
    { UTF8Decode 会把 BOM 解成 U+FEFF，必须去掉，否则路径开头多一个不可见字符。 }
    if (Length(Text) > 0) and (Ord(Text[1]) = $FEFF) then
      Delete(Text, 1, 1);
  end
  else
  begin
    Text := UTF8Decode(Raw);
    Reencoded := UTF8Encode(Text);
    if Reencoded <> Raw then
      { 不是合法 UTF-8：按系统 ANSI 代码页还原（0.1.0 老标记）。 }
      Text := String(Raw);
  end;
  { 三种写法都可能带 CRLF / 末尾空格；统一 Trim 后再去掉成对引号。 }
  Text := Trim(Text);
  if (Length(Text) >= 2) and (Text[1] = '"') and (Text[Length(Text)] = '"') then
    Text := Trim(Copy(Text, 2, Length(Text) - 2));
  Result := Text;
end;

{ 新版安装器在卸载键里同时记录解析后的数据目录（REG_SZ，Unicode 原生，
  中文/空格/emoji 都能无损往返）。升级与卸载优先读它；旧版安装没有这个值，
  才回落到 ANSI marker。 }
function RegisteredDataDir(const ForDir: String): String;
var
  Dir: String;
  Data: String;
begin
  { 只认 InstallLocation 指向本副本的登记（第三十八批 C，同 PS1
    Get-RegisteredDataDir 29C 守卫）：此前 HKCU/HKLM DataDir 只要
    存在就沿用，另一份副本的登记数据目录会被升级沿用、卸载误认。
    逐 hive 核对，HKCU 登记指向别处时不挡 HKLM 本副本登记。 }
  Result := '';
  if ForDir = '' then
    Exit;
  Dir := '';
  Data := '';
  if RegQueryStringValue(HKCU, UninstallKeyPath, 'InstallLocation', Dir) and
     (CompareText(RemoveBackslashUnlessRoot(Dir),
        RemoveBackslashUnlessRoot(ForDir)) = 0) and
     RegQueryStringValue(HKCU, UninstallKeyPath, 'DataDir', Data) and
     (Data <> '') then
    Result := Data
  else
  begin
    Dir := '';
    Data := '';
    if RegQueryStringValue(HKLM, UninstallKeyPath, 'InstallLocation', Dir) and
       (CompareText(RemoveBackslashUnlessRoot(Dir),
          RemoveBackslashUnlessRoot(ForDir)) = 0) and
       RegQueryStringValue(HKLM, UninstallKeyPath, 'DataDir', Data) and
       (Data <> '') then
      Result := Data;
  end;
end;

{ 给定路径所在的盘当前是否可访问（老安装的数据目录可能在已被拔掉的 D 盘上）。 }
function PathDriveUsable(const Path: String): Boolean;
var
  Drive: String;
begin
  Drive := ExtractFileDrive(Path) + '\';
  Result := GetDriveTypeW(Drive) <> 1;
end;

{ 找到所选目录最近的一个已存在父目录，用于写探测与查剩余空间。
  路径不存在时不能直接在目标位置写文件，否则会把“可创建”误判成“不可写”。 }
function WritableAncestor(const Dir: String): String;
var
  P: String;
  N: String;
begin
  P := Dir;
  while (P <> '') and (not DirExists(P)) do
  begin
    N := ExtractFileDir(P);
    if (N = '') or (N = P) then
    begin
      P := '';
      Break;
    end;
    P := N;
  end;
  Result := P;
end;

{ 已存在的目录是否真的可写（写探测文件再删）。目录不存在时**一律返回 False**：
  升级时如果 md 里记的旧目录已被拔盘/删掉，把它当成"可写"会让安装器在空路径上
  新建一个空库并继续用 —— 用户表现就是「升级完东西全没了」。需要允许"创建新
  目录"的场景请用 DirCreatable。 }
function DirWritable(const Dir: String): Boolean;
var
  Probe: String;
begin
  Result := False;
  if not DirExists(Dir) then
    Exit;
  Probe := Dir + '\' + '.jarvis-write-probe.tmp';
  if SaveStringToFile(Probe, 'probe', False) then
  begin
    DeleteFile(Probe);
    Result := True;
  end;
end;

{ 目录（或其最近的已存在父目录）是否可写：允许目标目录尚不存在（全新安装、
  /DATA= 指向新目录时由安装器创建）。只用于"创建新目录"的校验。 }
function DirCreatable(const Dir: String): Boolean;
var
  Base: String;
  Probe: String;
begin
  Result := False;
  Base := WritableAncestor(Dir);
  if Base = '' then
    Exit;
  Probe := Base + '\' + '.jarvis-write-probe.tmp';
  if SaveStringToFile(Probe, 'probe', False) then
  begin
    DeleteFile(Probe);
    Result := True;
  end;
end;

{ 所选目录所在盘剩余空间（MB）；无法获取时返回 -1。 }
function DriveFreeMB(const Dir: String): Int64;
var
  Base: String;
  FreeBytes: Int64;
  TotalBytes: Int64;
begin
  Result := -1;
  Base := WritableAncestor(Dir);
  if Base = '' then
  begin
    Base := ExtractFileDrive(Dir);
    if Base = '' then
      Exit;
    Base := Base + '\';
  end;
  if GetSpaceOnDisk64(Base, FreeBytes, TotalBytes) then
    Result := FreeBytes div (1024 * 1024);
end;

{ 判断数据目录里是否真的有用户内容，避免对空目录做无意义的删除询问。 }
function DataDirHasContent(const Dir: String): Boolean;
var
  FindRec: TFindRec;
  Found: Boolean;
begin
  Found := False;
  if FindFirst(Dir + '\*', FindRec) then
  begin
    try
      repeat
        if (FindRec.Name <> '.') and (FindRec.Name <> '..') then
        begin
          Found := True;
        end;
      until Found or not FindNext(FindRec);
    finally
      FindClose(FindRec);
    end;
  end;
  Result := Found;
end;

{ 目录里是否已有账号 / 员工 / 记忆这类**真实用户数据**。

  只看"目录存在"或"目录非空"不够：D:\JarvisData 可能是上一次安装刚建的空壳
  （config/、logs/ 都在，但没有账号）。判断真实数据的锚点是随包代码实际落盘的
  文件名（见 scripts/launch_installed.py 的环境变量与 src/upgrade/backups.py）：
  * config\human_identities.json / auth_secrets.json —— 账号与登录凭据；
  * workspace\jarvis_employees.json —— 员工；
  * memory_store.db / conversation_store.db / audit_store.db —— 记忆、对话、审计。

  注意：单独一个 config\integrity.key **不算**用户数据。它只是完整性校验材料，
  骨架目录（上一次安装建了 config\ 但没登录过）里也可能有；把它当"有用户数据"
  会让重装选中空骨架、连不上真实账号，旧凭据变孤儿。 }
function DataDirHasUserData(const Dir: String): Boolean;
begin
  Result := False;
  if not DirExists(Dir) then
    Exit;
  Result :=
    FileExists(Dir + '\config\human_identities.json') or
    FileExists(Dir + '\config\auth_secrets.json') or
    FileExists(Dir + '\workspace\jarvis_employees.json') or
    FileExists(Dir + '\memory_store.db') or
    FileExists(Dir + '\conversation_store.db') or
    FileExists(Dir + '\audit_store.db');
end;

{ 目录存在、所在盘可访问、且当前账户可写。升级沿用旧目录时必须三项都成立。 }
function ExistingWritable(const Dir: String): Boolean;
begin
  Result := (Dir <> '') and DirExists(Dir) and PathDriveUsable(Dir) and DirWritable(Dir);
end;

{ 在"上次记录/可探测"的候选目录里挑一个可沿用的，返回空表示没有。

  两轮优先级：
  1. 已存在、可写、且**确实有用户数据** —— 这是必须优先的老目录；即使另一个
     候选是"存在但空"的新目录，也不能选它（否则就是「升级完东西全没了」）。
  2. 已存在且可写（数据可能只是刚跑过一次、还没有账号），作为次优沿用。
  Source 返回命中的来源（注册表 / 标记文件 / 探测），供日志写明依据。 }
function PickRecordedDataDir(const RegData, FileData, LegacyData: String;
  var Source: String): String;
var
  Candidates: TArrayOfString;
  Names: TArrayOfString;
  I: Integer;
begin
  Result := '';
  Source := '';
  SetArrayLength(Candidates, 3);
  SetArrayLength(Names, 3);
  Candidates[0] := RegData;    Names[0] := '注册表';
  Candidates[1] := FileData;   Names[1] := '标记文件';
  Candidates[2] := LegacyData; Names[2] := '探测';
  for I := 0 to 2 do
    if ExistingWritable(Candidates[I]) and DataDirHasUserData(Candidates[I]) then
    begin
      Result := Candidates[I];
      Source := Names[I];
      Exit;
    end;
  for I := 0 to 2 do
    if ExistingWritable(Candidates[I]) then
    begin
      Result := Candidates[I];
      Source := Names[I];
      Exit;
    end;
end;

{ 跨面登记（第二十五批 C）：四安装面共用同一登记集——本面卸载键
  GUID_is1 的 InstallLocation（HKCU/HKLM）+ LIUHAO GLOBAL\Jarvis
  的 InstallDir（NSIS 面写 HKLM、zip/ISS 面写 HKCU）。沙箱验收用异
  AppIdGuid 编译隔离，跨面读/写只对产品 GUID 生效：否则验收临时
  安装会被真实登记挡住，或把真实登记改指向临时目录。 }
function IsProductAppId: Boolean;
begin
  Result := CompareText('{#AppIdGuid}',
    '8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90') = 0;
end;

{ NSIS/zip 面登记的安装位置（HKLM 优先，再 HKCU），目录须存在。 }
function CrossFaceInstallDir: String;
var
  Dir: String;
begin
  Result := '';
  if not IsProductAppId then
    Exit;
  Dir := '';
  if RegQueryStringValue(HKLM, 'Software\LIUHAO GLOBAL\Jarvis',
       'InstallDir', Dir) and (Dir <> '') and DirExists(Dir) then
    Result := Dir
  else
  begin
    Dir := '';
    if RegQueryStringValue(HKCU, 'Software\LIUHAO GLOBAL\Jarvis',
         'InstallDir', Dir) and (Dir <> '') and DirExists(Dir) then
      Result := Dir
    else
    begin
      { NSIS 面 HKLM Uninstall\Jarvis 登记同沿用（第四十四批 C）：
        43C 守卫已查此键，沿用面不查则 LIUHAO/_is1 登记已失时
        默认不沿用现存副本、守卫又拒异目录，升级被卡死。 }
      Dir := '';
      if RegQueryStringValue(HKLM,
           'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
           'InstallLocation', Dir) and (Dir <> '') and
         DirExists(Dir) then
        Result := Dir
      else
      begin
        { 旧 32 位视图登记同沿用（第七十七批 C）：旧 NSI 装的
          HKLM 登记只在 WOW6432Node，本面 64 位安装模式读原生
          视图查不到，默认不沿用现存副本、守卫又拒异目录。 }
        Dir := '';
        if RegQueryStringValue(HKLM32,
             'Software\LIUHAO GLOBAL\Jarvis',
             'InstallDir', Dir) and (Dir <> '') and
           DirExists(Dir) then
          Result := Dir
        else
        begin
          Dir := '';
          if RegQueryStringValue(HKLM32,
               'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
               'InstallLocation', Dir) and (Dir <> '') and
             DirExists(Dir) then
            Result := Dir;
        end;
      end;
    end;
  end;
end;

{ 跨面登记的数据目录（第二十九批 C）：zip/NSI 面此前只把数据目录记在
  程序目录 data-dir.txt marker，marker 缺失时换面升级沿用不到、默认目录
  冒充，卸载也认不出自有数据目录。LIUHAO 登记集扩到 DataDir（PS1 收尾
  与本面 ssPostInstall 写）后在此回落；InstallDir 须指向目标程序目录才
  认，防读到另一份副本的数据目录。沙箱异 GUID 不读真实登记。 }
function CrossFaceDataDir(const TargetDir: String): String;
var
  Dir: String;
  Data: String;
begin
  Result := '';
  if (TargetDir = '') or (not IsProductAppId) then
    Exit;
  Dir := '';
  Data := '';
  if RegQueryStringValue(HKCU, 'Software\LIUHAO GLOBAL\Jarvis',
       'InstallDir', Dir) and
     (CompareText(RemoveBackslashUnlessRoot(Dir),
        RemoveBackslashUnlessRoot(TargetDir)) = 0) and
     RegQueryStringValue(HKCU, 'Software\LIUHAO GLOBAL\Jarvis',
       'DataDir', Data) and (Data <> '') then
    Result := Data
  else
  begin
    Dir := '';
    Data := '';
    if RegQueryStringValue(HKLM, 'Software\LIUHAO GLOBAL\Jarvis',
         'InstallDir', Dir) and
       (CompareText(RemoveBackslashUnlessRoot(Dir),
          RemoveBackslashUnlessRoot(TargetDir)) = 0) and
       RegQueryStringValue(HKLM, 'Software\LIUHAO GLOBAL\Jarvis',
         'DataDir', Data) and (Data <> '') then
      Result := Data;
  end;
end;

{ 上一次安装登记的安装位置（HKCU 优先，再 HKLM）。 }
function PreviousInstallLocation: String;
var
  Dir: String;
begin
  Result := '';
  Dir := '';
  if RegQueryStringValue(HKCU, UninstallKeyPath, 'InstallLocation', Dir) and DirExists(Dir) then
    Result := Dir
  else if RegQueryStringValue(HKLM, UninstallKeyPath, 'InstallLocation', Dir) and DirExists(Dir) then
    Result := Dir
  else
    { 换面升级：NSIS/zip 面登记的位置就是上一次安装位置，默认同目录
      覆盖并沿用其 data-dir.txt，而不是默认装出第二份。 }
    Result := CrossFaceInstallDir;
end;

{ 读命令行里的 /NAME=value（用于 /DIR、/DATA 与自重拉标记）。 }
function CmdParamValue(const Name: String): String;
var
  I: Integer;
  P: String;
begin
  Result := '';
  for I := 1 to ParamCount do
  begin
    P := RemoveQuotes(ParamStr(I));
    if CompareText(Copy(P, 1, Length(Name) + 1), Name + '=') = 0 then
      Result := RemoveQuotes(Copy(P, Length(Name) + 2, Length(P)));
  end;
end;

{ 程序组页永远不显示：组名固定（真实安装 = DefaultGroupName=Jarvis），用户没有可
  选择的内容。但页必须「存在」——一旦用 DisableProgramGroupPage=yes 把页关掉，
  Inno 就会无视命令行 /GROUP=，验收安装会写进真实用户的 Jarvis 组并在卸载时把
  整组删掉。ShouldSkipPage 只是跳过展示，/GROUP= 仍照常生效。 }
function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := (PageID = wpSelectProgramGroup);
end;

function InitializeSetup: Boolean;
var
  Marker: String;
  RegData: String;
  LegacyData: String;
  CmdDir: String;
  CmdData: String;
  SideBySide: Boolean;
  Picked: String;
  Source: String;
begin
  Result := True;

  { 第一件事就是抢互斥：必须在读/写 HKCU 卸载键、探测目录之前完成，第二个实例
    才能干净退出，不留下半写的注册表状态。 }
  if not AcquireSetupMutex then
  begin
    { 交互安装时明确告知；静默安装（/SILENT、/VERYSILENT）下不再弹框，
      直接以「已存在另一个安装」退出，避免自动化/无人值守场景被对话框挂住。 }
    if not WizardSilent then
      MsgBox(SetupMutexErrorMsg, mbError, MB_OK);
    Result := False;
    Exit;
  end;

#ifdef ProbeHoldSeconds
  { 仅并发自测构建（/DProbeHoldSeconds=N）启用：拿到互斥后停住 N 秒，让第二个
    实例有稳定重叠窗口；然后不安装直接退出。正式构建不会包含这段代码。 }
  Log('PROBE: 已取得互斥，停住 {#ProbeHoldSeconds} 秒供第二个实例撞击。');
  Sleep({#ProbeHoldSeconds} * 1000);
  Result := False;
  Exit;
#endif

  LegacyData := ExpandConstant('{#LegacyDataDir}');

  { 整机是否根本没有可用的非系统盘（只有 C 盘可用）。这个判定决定两件事：
    数据目录是否自动回退到 %LOCALAPPDATA%\Jarvis\data，以及备份根是否允许
    与数据一起落在 C 盘。在解析数据目录之前算一次，后面共用。 }
  NoNonSystemDrive := not UsableNonSystemDriveExists;
  if NoNonSystemDrive then
    Log('没有检测到可用的非系统盘：数据与备份都会放在 C 盘的 ' +
        ExpandConstant('{localappdata}') + '\Jarvis 下。');

  PrevInstallDir := PreviousInstallLocation;
  HasPrevInstall := PrevInstallDir <> '';

  { ---- 程序目录：显式 /DIR= 优先，其次老安装原路径，全新优先 D:\Jarvis ---- }
  { 显式目录必须先于沿用解析（第五十四批 C，同 zip PS1 -InstallDir 与
    NSI /D=）：此前旧登记排在 /DIR= 前，欢迎/就绪/回执文案报的是旧
    目录，而 Inno 原生 /DIR= 与下方 SideBySide 数据规则认的是显式
    目录，同一安装两处真相。显式异目录仍由 PrepareToInstall 的
    ConflictingInstallDir 零改动拒绝（同机一份），不靠吞掉参数。 }
  CmdDir := CmdParamValue('/DIR');
  if CmdDir <> '' then
    ResolvedAppDir := CmdDir
  else if HasPrevInstall then
    ResolvedAppDir := PrevInstallDir
  else if DDriveUsable then
    ResolvedAppDir := 'D:\Jarvis'
  else
  begin
    { Inno 6.7 的外层加载器独占原始安装包，Setup 无法自重拉（Exec 会被拒绝，
       错误码 5），所以这里不重启：有管理员权限就装真正的 Program Files，
       否则退到当前用户可写的 autopf 目录（非管理员 = %LOCALAPPDATA%\Programs）。
       两条都不需要提权、不会装到一半失败。 }
    if IsAdmin then
      ResolvedAppDir := ExpandConstant('{commonpf}\Jarvis')
    else
      ResolvedAppDir := ExpandConstant('{autopf}\Jarvis');
    ProgramFallback := True;
  end;

  { ---- 数据目录：必须与程序目录分离；默认 D:\JarvisData ---- }
  { 解析顺序（覆盖安装丢数据目录的完整修复）：
    1. /DATA= 显式指定，且该目录已有真实用户数据 —— 直接用它；
    2. /DATA= 指向不存在/空目录：优先沿用**已存在且确有用户数据**的记录目录
       （注册表 DataDir → 标记文件 → 旧默认位置探测），日志写「沿用已有数据目录」；
    3. 没带 /DATA= 的升级走同一套"沿用"逻辑；
    4. 全新安装默认 D:\JarvisData；只有它没有真实数据、而旧默认位置有时才用旧
       位置（兜底，防止以后再出现别的路径算错）；
    5. 记录到的目录都不存在/不可用时让用户选择，**绝不**在空路径上新建空库冒充
       老目录 —— 那就是「升级完东西全没了」。 }
  CmdData := CmdParamValue('/DATA');
  { 显式 /DIR 指向**另一个**程序目录 = 并装（side-by-side）或验收安装，不是升级。
    此时不能沿用本机已登记的老数据目录：那会让「装到新目录」的实例去读旧目录，
    现场表现为「新装的程序里账号/数据全不是自己的」，验收也永远拿不到干净的
    数据目录。只有 /DATA 明确指向已有用户数据的目录时才尊重它。 }
  SideBySide := HasPrevInstall and (CmdDir <> '') and
    (CompareText(RemoveBackslashUnlessRoot(CmdDir), RemoveBackslashUnlessRoot(PrevInstallDir)) <> 0);
  if SideBySide then
    Log('并装模式：/DIR=' + CmdDir + '，与已安装的程序目录 ' + PrevInstallDir + ' 不同，不沿用旧数据目录。');
  DataFallback := False;
  NeedDataDirChoice := False;
  DataDirProblem := '';

  RegData := '';
  Marker := '';
  if HasPrevInstall then
  begin
    RegData := RegisteredDataDir(PrevInstallDir);
    if RegData = '' then
      RegData := CrossFaceDataDir(PrevInstallDir);
    { 旧版 marker 可能是 ANSI / UTF-8 无 BOM / 带 BOM / 带换行，ReadDataDirMarker 全兼容。 }
    Marker := ReadDataDirMarker(PrevInstallDir + '\data-dir.txt');
  end;

  if CmdData <> '' then
  begin
    if DirExists(CmdData) and DataDirHasUserData(CmdData) then
      ResolvedDataDir := CmdData
    else
    begin
      Picked := '';
      Source := '';
      if HasPrevInstall and (not SideBySide) then
        Picked := PickRecordedDataDir(RegData, Marker, LegacyData, Source);
      if Picked <> '' then
      begin
        ResolvedDataDir := Picked;
        Log('沿用已有数据目录：' + Picked + '（来源：' + Source +
            '）；/DATA= 指定的 ' + CmdData + ' 没有已有用户数据。');
      end
      else if DirExists(CmdData) then
        { 目录真实存在但还没有用户数据，且没有老数据可保护：尊重显式选择。 }
        ResolvedDataDir := CmdData
      else if DirCreatable(CmdData) then
        { 全新安装 / 机器上确实没有老数据：/DATA= 指向的新目录允许创建。 }
        ResolvedDataDir := CmdData
      else
      begin
        ResolvedDataDir := '';
        NeedDataDirChoice := True;
        DataFallback := True;
        DataDirProblem := '/DATA= 指定的目录不可用：' + CmdData +
          '（所在磁盘不存在或当前账户不可写）。';
      end;
    end;
  end
  else if HasPrevInstall then
  begin
    Source := '';
    Picked := PickRecordedDataDir(RegData, Marker, LegacyData, Source);
    if Picked <> '' then
    begin
      ResolvedDataDir := Picked;
      if DataDirHasUserData(Picked) then
        Log('沿用已有数据目录：' + Picked + '（来源：' + Source + '）')
      else
        Log('使用上次记录的数据目录：' + Picked + '（来源：' + Source +
            '；目录里还没有用户数据）');
    end
    else
    begin
      ResolvedDataDir := '';
      NeedDataDirChoice := True;
      DataFallback := True;
      DataDirProblem := '这台机器上记录的数据目录都不存在或不可用' +
        '（注册表 DataDir、data-dir.txt 与旧默认位置都没有可用目录）。' +
        '为避免把新空目录当成老目录，安装器不会自动新建空库；请手动选择。';
      Log('未找到可沿用的数据目录：' + DataDirProblem);
    end;
  end
  else if DirExists(LegacyData) and DataDirHasUserData(LegacyData) and
          (not (DirExists('D:\JarvisData') and DataDirHasUserData('D:\JarvisData'))) then
  begin
    { 全新安装的兜底：D:\JarvisData 还没有真实数据，而旧默认位置有 —— 优先老目录。 }
    ResolvedDataDir := LegacyData;
    Log('沿用已有数据目录：' + LegacyData + '（来源：探测）');
  end
  else if DirExists('D:\JarvisData') and DataDirHasUserData('D:\JarvisData') then
  begin
    { 改名兜底：旧默认位置 D:\JarvisData 里已有真实数据（改名前装的）——
      优先沿用它，而不是在 D:\JarvisData 新建空库让老数据变孤儿。 }
    ResolvedDataDir := 'D:\JarvisData';
    Log('沿用已有数据目录：D:\JarvisData（来源：旧默认位置探测）');
  end
  else if DDriveUsable and DirCreatable('D:\JarvisData') then
  begin
    { 全新安装：D 盘可创建就必须落在 D:\JarvisData。 }
    ResolvedDataDir := 'D:\JarvisData';
  end
  else if NoNonSystemDrive and DirCreatable(LegacyData) then
  begin
    { 整机只有 C 盘：自动回退到旧默认位置，安装继续。
      不这样做的话，这类机器会在「数据目录」页与备份盘校验上双双卡死，
      而文档承诺的是「D 盘不可用 → 数据自动回退 %LOCALAPPDATA%\Jarvis\data」。
      显式 /DATA= 与已有数据目录的优先级在更前面，不受这里影响。
      （这里用 LegacyData，与 DefaultLegacyDataDir 同一个值；后者声明在本函数之后。） }
    ResolvedDataDir := LegacyData;
    DataFallback := True;
    DataDirProblem := '这台机器没有可用的非系统盘（D 盘等都不存在或不可写），' +
      '数据目录与升级备份都自动放在 C 盘的 ' +
      ExpandConstant('{localappdata}') + '\Jarvis 下；建议先确认 C 盘有足够的剩余空间。';
    Log('数据目录自动回退到 ' + ResolvedDataDir + '（没有可用的非系统盘）。');
  end
  else
  begin
    ResolvedDataDir := '';
    NeedDataDirChoice := True;
    DataFallback := True;
    DataDirProblem := '这台机器上 D 盘不可用（不存在 / 是可移动盘），' +
      '或 D:\JarvisData 当前不可写，不能默认把数据放在 D:\JarvisData。';
  end;

  { ---- D 盘不可用时程序目录已回退到 Program Files / 用户 Programs，见上；
         这里不再重启安装器（Inno 6.7 加载器独占自身 exe，自重拉会被拒绝）。 ---- }
  if ProgramFallback then
    Log('D 盘不可用，程序目录回退到 ' + ResolvedAppDir + '。');
  if NeedDataDirChoice then
    Log('数据目录需要用户选择：' + DataDirProblem);

end;

function GetDataDir(Param: String): String;
begin
  Result := ResolvedDataDir;
end;

{ 显示用：注册表里的 InstallLocation 常带尾随反斜杠，避免界面上出现 "D:\Jarvis\"。 }
function DirForDisplay(const Dir: String): String;
begin
  Result := Dir;
  if (Length(Result) > 3) and (Copy(Result, Length(Result), 1) = '\') then
    SetLength(Result, Length(Result) - 1);
end;

{ 0.1.0 及更早版本的默认数据目录（没有 marker 时唯一可能的数据在原地）。 }
function DefaultLegacyDataDir: String;
begin
  Result := ExpandConstant('{#LegacyDataDir}');
end;

{ 去尾随反斜杠后按 Windows 规则（大小写不敏感）比较两个目录。 }
function TrimTrailingSlash(const Dir: String): String;
begin
  Result := Dir;
  while (Length(Result) > 3) and (Result[Length(Result)] = '\') do
    SetLength(Result, Length(Result) - 1);
end;

function SameDir(const Left, Right: String): Boolean;
begin
  Result := CompareText(TrimTrailingSlash(Left), TrimTrailingSlash(Right)) = 0;
end;

{ 备份根：升级线明确要求由安装器下发，不允许默认落 C 盘，也不允许升级器
  静默退回数据目录。取值优先级：
    1) 命令行 /BACKUPS=目录；
    2) 构建参数 -UpgradeBackupRoot 注入的预处理宏；
    3) 数据目录所在盘 + \JarvisBackups（本项目即 D:\JarvisBackups）。
  这里只负责选路径；「默认推导结果落系统盘」的拒绝在 PrepareToInstall 里做。 }
function GetBackupRoot(Param: String): String;
var
  CliPath: String;
begin
  CliPath := Trim(ExpandConstant('{param:BACKUPS|}'));
  if CliPath <> '' then
  begin
    Result := TrimTrailingSlash(CliPath);
    Exit;
  end;
#ifdef UpgradeBackupRoot
  Result := TrimTrailingSlash(ExpandConstant('{#UpgradeBackupRoot}'));
#else
  { 没有可用非系统盘时，备份与数据一起放在 %LOCALAPPDATA%\Jarvis\backups
    （与升级器 default_backup_root 的最后退路一致）；否则仍按数据目录所在盘
    推导 <盘符>:\JarvisBackups。 }
  if NoNonSystemDrive then
    Result := TrimTrailingSlash(ExpandConstant('{localappdata}\Jarvis\backups'))
  else
    Result := TrimTrailingSlash(ExtractFileDrive(ResolvedDataDir) + '\JarvisBackups');
#endif
end;

{ 检查 Windows 目录名本身的合法性：保留设备名（CON/PRN/AUX/NUL/COM1-9/LPT1-9）
  与以点或空格结尾的段。这两类名字在 Win32 层有"别名"语义：

  * `DATA.` / `DATA ` 会被系统自动去掉尾点/尾空格，文件其实落在 `DATA`；
    安装器记下的 marker 与真实目录不同，后续升级就会对不上；
  * `CON`/`NUL` 等是设备名，CreateDir 报英文 "目录名称无效" 或干脆"成功"
    但随后建子目录失败（实测 WinError 267 / 3）。

  用户从向导里选不出可行动的处置办法，所以必须在安装前用中文拒绝。
  返回空字符串表示没有发现问题。

  通配字符字面化（第一百二十七批 C，同 zip PS1 ConvertTo-EscapedPath /
  NSI 清根登记口径）：[ ] 与反引号是合法 NTFS 目录名字符，本面 Win32
  调用字面处理、不拒绝（存量括号目录安装升级照常）；唯 PowerShell
  -Path 把 [1] 当字符类、反引号当转义，PS1 面已转义全部用户目录派生
  文件系统 -Path，三面同为字面名口径。 }
{ 路径是否含 . / .. 点段（第一百三十一批 C，同 zip PS1
  Assert-DirNameUsable、NSI JarvisCheckDirName 与
  JarvisGuardInstDir）：点段是路径别名，原始字符串前缀判定
  认不出解析后的真实树——zip 面此前跳过点段装成并原样登记，
  换面覆盖升级被本面名字预检挡死，卸载期点段登记绕两危险根
  判定把解析后的系统/用户根树摆到递归删前。合法目录名本身
  不是 . / ..，规范存量登记不误伤。 }
function HasDotSegment(const Dir: String): Boolean;
begin
  Result := (Pos('\..\', Dir) > 0) or (Pos('\.\', Dir) > 0) or
    ((Length(Dir) >= 3) and (Copy(Dir, Length(Dir) - 2, 3) = '\..')) or
    ((Length(Dir) >= 2) and (Copy(Dir, Length(Dir) - 1, 2) = '\.'));
end;

{ 路径是否含尾点/尾空格段（第一百三十六批 C，同 zip PS1
  Assert-SafeDedicatedDir、NSI JarvisGuardInstDir 与卸载删
  数据护栏）：129C 空段、130C 正斜杠、131C 点段拼写均已进
  两危险根判定，段尾点/尾空格此前只靠 DirNameIssue 顺带
  拒绝——Win32 规范化静默剥除段尾点/空格，用户根/Windows
  加尾点或尾空格即整棵树的别名拼写，系统树前缀与精确根
  全认不出，登记/marker 指此拼写时卸载候选照常摆到
  DelTree 确认前。段尾点/空格绝不是合法目录名（段内点/
  空格如 My.Data、Jarvis Data 不受影响），规范存量登记
  不误伤。 }
function HasTrailingDotOrSpaceSegment(const Dir: String): Boolean;
begin
  Result := (Pos('.\', Dir) > 0) or (Pos(' \', Dir) > 0) or
    ((Length(Dir) > 0) and
     ((Dir[Length(Dir)] = '.') or (Dir[Length(Dir)] = ' ')));
end;

{ 路径是否含 8.3 短名别名段（第一百三十七批 C，同 zip PS1
  Test-HasShortNameSegment、NSI JarvisGuardInstDir 与卸载删
  数据护栏）：129C 至 136C 各别名拼写均已进两危险根判定，
  NTFS 8.3 短名是同一别名的另一拼写且三面零覆盖——
  PROGRA~1 是 Program Files 本身、用户 profile 短名是用户
  根、DOCUME~1 是文档目录，原始字符串前缀与精确根全认
  不出，程序目录选短名根、数据/备份选 profile 短名根全
  放行装进共享根，数据嵌程序长名目录的短名拼写亦绕嵌套
  判定，登记/marker 指短名拼写时卸载候选照常摆到 DelTree
  确认前。段主干为别名形（1 至 6 字符加波浪号加数字、
  主干总长不超过 8、可选不超过 3 字符扩展名）即拒；长
  主干含波浪号数字、波浪号后非数字、长扩展名与段内点/
  空格合法名不是别名形，规范存量登记不误伤。 }
function HasShortNameSegment(const Dir: String): Boolean;
var
  Head, Part, Stem, Ext: String;
  Index, Dot, Tilde, I: Integer;
  Digits: Boolean;
begin
  Result := False;
  Head := Dir;
  while Length(Head) > 0 do
  begin
    Index := Length(Head);
    while (Index > 0) and (Head[Index] <> '\') do
      Index := Index - 1;
    Part := Copy(Head, Index + 1, Length(Head) - Index);
    if Part <> '' then
    begin
      Dot := Pos('.', Part);
      if Dot > 0 then
      begin
        Stem := Copy(Part, 1, Dot - 1);
        Ext := Copy(Part, Dot + 1, Length(Part) - Dot);
      end
      else
      begin
        Stem := Part;
        Ext := '';
      end;
      Tilde := Pos('~', Stem);
      if (Length(Stem) <= 8) and (Tilde >= 2) and (Tilde <= 7) and
         (Pos(' ', Stem) = 0) and
         ((Dot = 0) or ((Length(Ext) >= 1) and (Length(Ext) <= 3) and
                        (Pos('.', Ext) = 0) and (Pos(' ', Ext) = 0))) then
      begin
        Digits := Tilde < Length(Stem);
        for I := Tilde + 1 to Length(Stem) do
          if Pos(Stem[I], '0123456789') = 0 then
            Digits := False;
        if Digits then
        begin
          Result := True;
          Exit;
        end;
      end;
    end;
    if Index = 0 then
      Break;
    SetLength(Head, Index - 1);
  end;
end;

function DirNameIssue(const Dir: String): String;
var
  Head, Part, Stem: String;
  Index, Dot, Ch: Integer;
begin
  Result := '';
  { 连续反斜杠三面一致（第一百二十九批 C，同 zip PS1
    Assert-DirNameUsable、NSI JarvisCheckDirName 与
    JarvisGuardInstDir）：本面危险根/嵌套判定是原始字符串
    前缀比较、空段此前跳过，双斜杠 Windows/JarvisData 树与
    数据嵌程序目录全绕过护栏装进真实树（Win32 建目录折叠
    空段），登记原样双斜杠后换面升级被 PS1 折叠判定挡死，
    卸载删树护栏同绕。预检同拒空段零改动；自第三字符起查，
    UNC 首双斜杠放行，合法存量目录名无空段不误伤。 }
  if Pos('\\', Copy(Dir, 3, Length(Dir))) > 0 then
  begin
    Result := '路径含连续反斜杠（中间有空目录段），请改用单个反斜杠分隔的普通路径。';
    Exit;
  end;
  { 正斜杠分隔符三面一致（第一百三十批 C，同 zip PS1
    Assert-DirNameUsable、NSI JarvisCheckDirName 与
    JarvisGuardInstDir）：本面危险根/嵌套判定是原始字符串
    前缀比较、只认反斜杠为段界，分段只切反斜杠且非法字符集
    不含 /，C:\Windows/Jarvis 程序目录、C:\Windows/JarvisData
    数据目录、数据嵌程序目录 D:\Jarvis/data 全绕过护栏装进真实
    树（Win32 建目录认 / 为分隔符），登记原样混写后换面升级
    被 PS1 规范化判定挡死，卸载删树护栏同绕。预检同拒正斜杠
    零改动；合法目录名本身不含 /，规范存量登记不误伤。 }
  if Pos('/', Dir) > 0 then
  begin
    Result := '路径含正斜杠分隔符，请改用反斜杠分隔的普通路径。';
    Exit;
  end;
  { 8.3 短名别名段三面一致（第一百三十七批 C，同 zip PS1
    Assert-DirNameUsable、NSI JarvisCheckDirName）：短名是
    系统/用户根的别名拼写，原始字符串护栏认不出，预检
    点名拒绝零改动，请改用完整长目录名；长主干含波浪号
    数字等非别名形合法名不拒绝。 }
  if HasShortNameSegment(Dir) then
  begin
    Result := '路径含 8.3 短名别名段（如 PROGRA~1 是 Program Files 的短名），' +
      '那是系统/用户目录的别名拼写。请改用完整长目录名（默认 D:\Jarvis / D:\JarvisData）。';
    Exit;
  end;
  Head := Dir;
  while Length(Head) > 3 do
  begin
    Index := Length(Head);
    while (Index > 0) and (Copy(Head, Index, 1) <> '\') do
      Index := Index - 1;
    if Index = 0 then
      Break;
    Part := Copy(Head, Index + 1, Length(Head) - Index);
    if Part <> '' then
    begin
      { . / .. 点段三面一致（第一百三十一批 C，同 zip PS1
        Assert-DirNameUsable、NSI JarvisCheckDirName）：此前靠尾点
        判定顺带拒绝、文案误称尾点别名，zip 面更显式跳过点段装
        成原样登记、换面升级到本面才被挡死。显式点名拒绝零改动。 }
      if (Part = '.') or (Part = '..') then
      begin
        Result := '路径含 . / .. 点段，请改用不带点段的普通路径。';
        Exit;
      end;
      { 非法字符三面一致（第一百二十八批 C，同 PS1
        Assert-DirNameUsable、NSI JarvisCheckDirName）：此前只查保留
        名/尾点尾空格，段含 * ? 双引号 < > | 或段内冒号（ADS 流名）
        一路放行到停服/清根/复制阶段才由 OS 英文报错中途失败，冒号
        更可能建出数据流而非目录。预检同集零改动拒绝；合法 [ ]/反
        引号（127C 字面化）不拒绝。盘符冒号不在段内，不误伤。 }
      for Ch := 1 to Length(Part) do
        if Pos(Copy(Part, Ch, 1), '*?"<>|:') > 0 then
        begin
          Result := '「' + Part + '」含 Windows 目录名不允许的字符' +
            '（* ? 双引号 < > | :），这样的目录建不出来。';
          Exit;
        end;
      if (Copy(Part, Length(Part), 1) = '.') or
         (Copy(Part, Length(Part), 1) = ' ') then
      begin
        Result := '「' + Part + '」以点或空格结尾。Windows 会自动去掉结尾的点/空格，' +
          '文件实际落在另一个名字下，安装器记录的路径就会对不上。';
        Exit;
      end;
      { 保留设备名完整集三面一致（第一百三十二批 C，同 zip PS1
        Assert-DirNameUsable、NSI JarvisCheckDirName）：此前三面清单
        只到 CON/PRN/AUX/NUL + COM1-9/LPT1-9，漏了 Windows 同样
        保留的控制台设备名 CONIN$/CONOUT$ 与上标数字形 COM/LPT
        上标一二三（微软命名规则把上标数字读作数字，带扩展名同样
        保留，上标以 Chr 码点拼写防脚本编码改字）——段含这类名字
        的程序/数据/备份目录一路放行预检，停服/清根之后建目录才
        由 OS 报错中途失败。预检同集零改动拒绝；COM0/LPT0 是
        Win32 可建的合法名，不拒绝、不误伤存量目录。 }
      Stem := Part;
      Dot := Pos('.', Stem);
      if Dot > 0 then
        Stem := Copy(Stem, 1, Dot - 1);
      if CompareText(Stem, 'CON') = 0 then
        Result := '「' + Part + '」是 Windows 保留设备名（CON），不能用作目录名。'
      else if CompareText(Stem, 'PRN') = 0 then
        Result := '「' + Part + '」是 Windows 保留设备名（PRN），不能用作目录名。'
      else if CompareText(Stem, 'AUX') = 0 then
        Result := '「' + Part + '」是 Windows 保留设备名（AUX），不能用作目录名。'
      else if CompareText(Stem, 'NUL') = 0 then
        Result := '「' + Part + '」是 Windows 保留设备名（NUL），不能用作目录名。'
      else if (CompareText(Stem, 'COM1') = 0) or (CompareText(Stem, 'COM2') = 0) or
              (CompareText(Stem, 'COM3') = 0) or (CompareText(Stem, 'COM4') = 0) or
              (CompareText(Stem, 'COM5') = 0) or (CompareText(Stem, 'COM6') = 0) or
              (CompareText(Stem, 'COM7') = 0) or (CompareText(Stem, 'COM8') = 0) or
              (CompareText(Stem, 'COM9') = 0) or (CompareText(Stem, 'LPT1') = 0) or
              (CompareText(Stem, 'LPT2') = 0) or (CompareText(Stem, 'LPT3') = 0) or
              (CompareText(Stem, 'LPT4') = 0) or (CompareText(Stem, 'LPT5') = 0) or
              (CompareText(Stem, 'LPT6') = 0) or (CompareText(Stem, 'LPT7') = 0) or
              (CompareText(Stem, 'LPT8') = 0) or (CompareText(Stem, 'LPT9') = 0) or
              (CompareText(Stem, 'COM' + Chr(185)) = 0) or
              (CompareText(Stem, 'COM' + Chr(178)) = 0) or
              (CompareText(Stem, 'COM' + Chr(179)) = 0) or
              (CompareText(Stem, 'LPT' + Chr(185)) = 0) or
              (CompareText(Stem, 'LPT' + Chr(178)) = 0) or
              (CompareText(Stem, 'LPT' + Chr(179)) = 0) then
        Result := '「' + Part + '」是 Windows 保留设备名（COM/LPT 端口），不能用作目录名。'
      else if (CompareText(Stem, 'CONIN$') = 0) or
              (CompareText(Stem, 'CONOUT$') = 0) then
        Result := '「' + Part + '」是 Windows 保留设备名（CONIN$/CONOUT$ 控制台设备），不能用作目录名。';
      if Result <> '' then
        Exit;
    end;
    SetLength(Head, Index - 1);
  end;
end;

{ Dir 是否位于 Parent 之下（含相等）。用于禁止把数据目录放进程序目录。 }
function IsSameOrChildDir(const Dir, Parent: String): Boolean;
var
  Base: String;
  Head: String;
begin
  Base := TrimTrailingSlash(Parent);
  Head := TrimTrailingSlash(Dir);
  if Length(Head) < Length(Base) then
  begin
    Result := False;
    Exit;
  end;
  Result := CompareText(Copy(Head, 1, Length(Base)), Base) = 0;
  if Result and (Length(Head) > Length(Base)) then
    Result := Head[Length(Base) + 1] = '\';
end;

{ 数据目录不允许落在 Program Files（含 autopf：非管理员时是
  %LOCALAPPDATA%\Programs）。那里是程序目录，卸载/升级会被一起清理；
  用户数据必须与程序目录分开。 }
function IsProtectedProgramDir(const Dir: String): Boolean;
begin
  Result :=
    IsSameOrChildDir(Dir, ExpandConstant('{commonpf}')) or
    IsSameOrChildDir(Dir, ExpandConstant('{commonpf32}')) or
    IsSameOrChildDir(Dir, ExpandConstant('{commonpf64}')) or
    IsSameOrChildDir(Dir, ExpandConstant('{autopf}'));
end;

{ UNC 共享根判定（第一百三十三批 C，同 zip PS1
  Assert-SafeDedicatedDir、NSI 卸载删数据护栏，安装期 /DATA=
  /BACKUPS= 经 PS1 预检同享）：126C 放行 UNC 子目录（网络盘
  数据警告后可用），但共享根本身 \\nas\share 是盘根 D:\ 的
  UNC 等价物——124C 只拒盘根，本判定此前只查长度与
  ExtractFileDrive 非空（对 \\nas\share 返回整串），共享根作
  数据/备份目录全放行：账号库与 Key 散落整个共享文件夹，
  卸载删数据更把整共享摆到 DelTree 确认前，连带删无关文件。
  专用目录必须在共享根之下至少一层（\\nas\share\JarvisData
  放行）；裸 \\nas 与 \\nas\share 反斜杠总数不超过 3 即共享
  根（连续反斜杠另由危险根判定同拒，不靠计数放行）。 }
function IsUncShareRoot(const Dir: String): Boolean;
var
  Full: String;
  I, Slashes: Integer;
begin
  Full := TrimTrailingSlash(Dir);
  Result := False;
  if Copy(Full, 1, 2) <> '\\' then
    Exit;
  Slashes := 0;
  for I := 1 to Length(Full) do
    if Full[I] = '\' then
      Slashes := Slashes + 1;
  Result := Slashes <= 3;
end;

{ UNC 管理共享判定（第一百三十四批 C，同 zip PS1
  Assert-SafeDedicatedDir、NSI 卸载删数据护栏，安装期 /DATA=
  /BACKUPS= 经 PS1 预检同享）：133C 拒共享根本身、124C 拒本地
  系统/用户根，但管理共享是整盘别名——主机是本机（localhost/
  本机名/本机 IP）时 \\localhost\C$\Windows\JarvisData 即
  本地系统树、\\localhost\C$\Users\<用户> 即用户根、
  \\localhost\D$\Jarvis\data 更嵌进程序目录，系统树前缀/
  精确根/程序数据嵌套判定全认不出别名，账号库与 Key 装进
  系统树、卸载删数据把该树摆到 DelTree 确认前。ADMIN$ 是
  Windows 目录本身的同类别名。盘符$/ADMIN$ 在任何主机上都
  不是专用数据共享（整盘/系统根暴露、需管理员凭据），共享段
  为盘符$ 或 ADMIN$ 即危险；专用共享子目录
  （\\nas\share\JarvisData，126C/133C）照常放行，程序目录
  本就拒一切 UNC 路径。 }
function IsUncAdminShare(const Dir: String): Boolean;
var
  Full, Rest, Share: String;
  Slash: Integer;
begin
  Full := TrimTrailingSlash(Dir);
  Result := False;
  if Copy(Full, 1, 2) <> '\\' then
    Exit;
  Rest := Copy(Full, 3, Length(Full));
  Slash := Pos('\', Rest);
  if Slash = 0 then
    Exit;
  Rest := Copy(Rest, Slash + 1, Length(Rest));
  Slash := Pos('\', Rest);
  if Slash > 0 then
    Share := Copy(Rest, 1, Slash - 1)
  else
    Share := Rest;
  Result := (CompareText(Share, 'ADMIN$') = 0) or
    ((Length(Share) = 2) and (Copy(Share, 2, 1) = '$') and
     (Pos(Uppercase(Copy(Share, 1, 1)),
          'ABCDEFGHIJKLMNOPQRSTUVWXYZ') > 0));
end;

{ 设备命名空间别名判定（第一百三十五批 C，同 zip PS1
  Assert-SafeDedicatedDir、NSI 卸载删数据护栏，安装期 /DATA=
  /BACKUPS= 经 PS1 预检同享）：133C 拒共享根本身、134C 拒
  管理共享，但 Win32 设备命名空间前缀是同一别名的另一拼写
  ——主机是本机时设备前缀加 UNC 加 localhost 加 C$ 加
  Windows 即本地系统树、设备前缀加盘符加 Users 加用户即
  用户根、Volume GUID 形式同理，ExtractFileDrive 非空、
  共享段是问号或点段（永不为 ADMIN$ 或盘符$）、系统树
  前缀与精确根全认不出。安装期此前只靠 DirNameIssue 顺带
  拒绝（问号非法字符、点段），本判定本身不认此别名，登记
  /marker 指设备前缀时卸载候选照常摆到 DelTree 确认前。
  设备命名空间前缀绝不是专用数据/备份目录；普通盘符目录
  与专用共享子目录照常放行，程序目录本就拒一切双反斜杠
  路径。 }
function IsDeviceNamespaceDir(const Dir: String): Boolean;
var
  Full: String;
begin
  Full := TrimTrailingSlash(Dir);
  Result := (Copy(Full, 1, 4) = '\\?\') or
    (Copy(Full, 1, 4) = '\\.\');
end;

{ 盘根系统托管根判定（第一百四十八批 C，同 zip PS1 两 Assert、
  NSI JarvisRejectSharedRootExact）：147C 拒本地 shell 缓存根、
  138C 至 146C 拒共享/别名/内容/容器/同步/shell 根，但盘根
  系统托管根三面零覆盖——任意盘直子的 $Recycle.Bin/System
  Volume Information/Config.Msi/MSOCache 与系统盘直子的
  PerfLogs/Recovery/Boot/EFI 本身可选作程序/数据/备份目录：
  账号库与 Key 落进回收站/还原点/MSI 缓存/恢复与引导树，
  清空回收站、磁盘清理与系统还原例行处置，登记/marker 指
  之时卸载候选摆到 DelTree 确认前连带删整棵托管树。精确
  相等即危险；专用子目录（$Recycle.Bin\JarvisData 等）与非
  系统盘同名普通目录（D:\Recovery、D:\Boot）照常放行。
  系统盘升级暂存根精确同拒（第一百四十九批 C，同 zip PS1 两
  Assert、NSI JarvisRejectSharedRootExact）：148C 拒盘根系统
  托管根，但系统盘直子的 Windows.old/$WINDOWS.~BT/
  $WINDOWS.~WS/$WinREAgent/$GetCurrent/$SysReset/ESD/
  Windows10Upgrade 升级暂存与旧系统回滚根三面零覆盖——选作
  程序/数据/备份目录，账号库与 Key 落进磁盘清理/存储感知/
  升级完成例行整树删除的树（Windows.old 约十日后自动清），
  登记/marker 指之时卸载候选摆到 DelTree 确认前连带删回滚
  与暂存整树。只认系统盘根直子精确相等；专用子目录
  （Windows.old\JarvisData 等）与非系统盘同名普通目录
  （D:\Windows.old、D:\ESD）照常放行。 }
function IsDriveRootSystemDir(const Dir: String): Boolean;
var
  Full, Leaf: String;
begin
  Full := TrimTrailingSlash(Dir);
  Result := False;
  if (Length(Full) <= 3) or (Copy(Full, 2, 1) <> ':') or
     (Copy(Full, 3, 1) <> '\') then
    Exit;
  Leaf := Copy(Full, 4, Length(Full));
  if Pos('\', Leaf) > 0 then
    Exit;
  Result := (CompareText(Leaf, '$Recycle.Bin') = 0) or
    (CompareText(Leaf, 'System Volume Information') = 0) or
    (CompareText(Leaf, 'Config.Msi') = 0) or
    (CompareText(Leaf, 'MSOCache') = 0);
  if (not Result) and
     (CompareText(Copy(Full, 1, 2),
        ExtractFileDrive(ExpandConstant('{win}'))) = 0) then
    Result := (CompareText(Leaf, 'PerfLogs') = 0) or
      (CompareText(Leaf, 'Recovery') = 0) or
      (CompareText(Leaf, 'Boot') = 0) or
      (CompareText(Leaf, 'EFI') = 0) or
      (CompareText(Leaf, 'Windows.old') = 0) or
      (CompareText(Leaf, '$WINDOWS.~BT') = 0) or
      (CompareText(Leaf, '$WINDOWS.~WS') = 0) or
      (CompareText(Leaf, '$WinREAgent') = 0) or
      (CompareText(Leaf, '$GetCurrent') = 0) or
      (CompareText(Leaf, '$SysReset') = 0) or
      (CompareText(Leaf, 'ESD') = 0) or
      (CompareText(Leaf, 'Windows10Upgrade') = 0);
end;

{ 数据/备份危险根判定（第一百二十四批 C，同 zip PS1
  Assert-SafeDedicatedDir、NSI 经 PS1 -PreflightOnly 同享，卸载
  删数据护栏同 NSI 95C 精确根集）：程序目录 24C 已拒盘根/系统
  树/用户目录根，数据此前只拒 Program Files 树、备份只查名/
  可写/嵌套——/DATA=D:\、/DATA=%USERPROFILE%（桌面/文档/
  LOCALAPPDATA/APPDATA/TEMP 本身）、/DATA=C:\Windows\... 与
  同类 /BACKUPS= 全放行装成，账号库与 Key 写进共享根；卸载删
  数据时 NSI 95C 拒绝询问（秘密无受支持干净移除路径），本面
  此前却把整棵用户目录/桌面/系统树摆到 DelTree 确认前。数据
  与备份必须是专用目录：盘根/无盘符、Windows 与 System32 树、
  用户目录根精确集一律拒绝（子目录如桌面\JarvisData 放行）。
  相对/盘符相对路径三面一致（第一百二十六批 C，同 zip PS1 两
  Assert 查原始路径、NSI 护栏查第三字符、/DATA=、/BACKUPS= 经
  PS1 预检同享）：此前本判定只拒无盘符相对路径，
  /DATA=D:JarvisData、/BACKUPS=D:JarvisBackups 盘符相对放行，
  原样登记 marker/注册表/HKCU Environment 后按应用/升级器/
  卸载器各自 cwd 解析，数据分裂看似丢失、卸载删另一棵树。
  ExtractFileDrive 对 D:JarvisData 返回 D: 查不出来，须显式查
  第二字符冒号且第三字符非反斜杠（UNC 第二字符非冒号放行）。 }
function IsDangerousDedicatedDir(const Dir: String): Boolean;
var
  Full: String;
begin
  Full := TrimTrailingSlash(Dir);
  Result :=
    (Length(Full) <= 3) or
    (ExtractFileDrive(Full) = '') or
    { 连续反斜杠同拒（第一百二十九批 C）：卸载候选双斜杠登记不得绕删树护栏。 }
    (Pos('\\', Copy(Full, 3, Length(Full))) > 0) or
    { 正斜杠同拒（第一百三十批 C）：卸载候选混写登记不得绕删树护栏。 }
    (Pos('/', Full) > 0) or
    { 点段同拒（第一百三十一批 C）：卸载候选点段登记不得绕删树护栏。 }
    HasDotSegment(Full) or
    { 尾点/尾空格段同拒（第一百三十六批 C）：卸载候选尾点尾空格登记不得绕删树护栏。 }
    HasTrailingDotOrSpaceSegment(Full) or
    { 8.3 短名别名段同拒（第一百三十七批 C）：卸载候选短名登记不得绕删树护栏。 }
    HasShortNameSegment(Full) or
    { UNC 共享根同拒（第一百三十三批 C）：共享根本身不是专用目录，卸载候选同剔。 }
    IsUncShareRoot(Full) or
    { UNC 管理共享同拒（第一百三十四批 C）：整盘/系统根别名不是专用目录，卸载候选同剔。 }
    IsUncAdminShare(Full) or
    { 设备命名空间别名同拒（第一百三十五批 C）：系统/用户树别名拼写不是专用目录，卸载候选同剔。 }
    IsDeviceNamespaceDir(Full) or
    ((Copy(Full, 2, 1) = ':') and (Copy(Full, 3, 1) <> '\')) or
    IsSameOrChildDir(Full, ExpandConstant('{win}')) or
    IsSameOrChildDir(Full, ExpandConstant('{sys}')) or
    SameDir(Full, ExpandConstant('{%USERPROFILE}')) or
    SameDir(Full, ExpandConstant('{userdocs}')) or
    SameDir(Full, ExpandConstant('{userdesktop}')) or
    SameDir(Full, ExpandConstant('{localappdata}')) or
    SameDir(Full, ExpandConstant('{userappdata}')) or
    SameDir(Full, ExpandConstant('{tmp}')) or
    { 共享系统根精确同拒（第一百三十八批 C，同 zip PS1
      Assert-SafeDedicatedDir、NSI 卸载删数据护栏，安装期
      /DATA=、/BACKUPS= 经 PS1 预检同享）：124C 精确根集只列
      用户目录根，%ProgramData%、profiles 根（USERPROFILE 父
      目录，通常 C:\Users）与 %PUBLIC%（C:\Users\Public）
      三面全漏——数据/备份选共享根全放行，账号库与 Key 落进
      本机所有用户可读的共享树，登记/marker 指共享根时卸载
      候选照常摆到 DelTree 确认前连带整树。精确相等即危险；
      专用子目录（ProgramData\JarvisData、Public\JarvisData）
      照常放行，规范存量登记不误伤。 }
    SameDir(Full, ExpandConstant('{commonappdata}')) or
    SameDir(Full, ExpandConstant('{%PUBLIC}')) or
    SameDir(Full, ExtractFileDir(ExpandConstant('{%USERPROFILE}'))) or
    { 旧式 profile 别名根精确同拒（第一百三十九批 C，同 zip PS1
      两 Assert 精确根集、NSI JarvisRejectSharedRootExact）：
      138C 拒 profiles 根/Public/ProgramData 本身、124C/125C 拒
      profile/文档/桌面/APPDATA/LOCALAPPDATA 本身，但 Windows
      兼容 junction 别名三面零覆盖——系统盘 Documents and
      Settings 即 profiles 根、其下 profile 叶名即 USERPROFILE
      本身、profiles 根下 Default 是模板 profile（账号库与 Key
      落模板会被每个新建用户继承）、Default User 是其 junction
      别名、USERPROFILE 下 Application Data/Local Settings
      （含其 Application Data）/My Documents 即 APPDATA/
      LOCALAPPDATA/文档。别名根选作程序/数据/备份目录装进别名
      指向的共享/用户树，登记/marker 指别名根时卸载候选照常摆
      到 DelTree 确认前连带整树。精确相等即危险；专用子目录
      （Application Data\JarvisData 等）照常放行。 }
    SameDir(Full, ExtractFileDrive(ExpandConstant('{win}')) +
      '\Documents and Settings') or
    SameDir(Full, ExtractFileDrive(ExpandConstant('{win}')) +
      '\Documents and Settings\' +
      ExtractFileName(ExpandConstant('{%USERPROFILE}'))) or
    SameDir(Full, ExtractFileDir(ExpandConstant('{%USERPROFILE}')) +
      '\Default') or
    SameDir(Full, ExtractFileDir(ExpandConstant('{%USERPROFILE}')) +
      '\Default User') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Application Data') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Local Settings') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Local Settings\Application Data') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\My Documents') or
    { 用户内容根精确同拒（第一百四十批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：124C/125C 拒
      profile/文档/桌面/APPDATA/LOCALAPPDATA 本身、138C 拒共享
      根、139C 拒旧式别名根，但同类用户内容已知文件夹
      Downloads/Pictures/Music/Videos 本身三面零覆盖——选作
      程序/数据/备份目录，文件散落下载与媒体整树、账号库与
      Key 混进用户内容，登记/marker 指内容根时卸载候选照常摆
      到 DelTree 确认前连带删全部下载与媒体。精确相等即危险；
      专用子目录（Downloads\JarvisData 等）照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Downloads') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Pictures') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Music') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Videos') or
    { AppData 容器根精确同拒（第一百四十一批 C，同 zip PS1 两
      Assert 精确根集、NSI JarvisRejectSharedRootExact）：124C
      拒 APPDATA（Roaming）/LOCALAPPDATA（Local）本身、138C 拒
      共享根、139C 拒旧式别名根、140C 拒用户内容根，但二者父
      容器 USERPROFILE 下 AppData 与其下 LocalLow 三面零覆盖
      ——数据/备份选容器根，账号库与 Key 混进全部应用设置树，
      登记/marker 指容器根时卸载候选照常摆到 DelTree 确认前
      连带删全部应用数据。精确相等即危险；专用子目录
      （AppData\JarvisData 等）照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\AppData') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\AppData\LocalLow') or
    { OneDrive 同步根精确同拒（第一百四十二批 C，同 zip PS1 两
      Assert 精确根集、NSI JarvisRejectSharedRootExact）：141C
      拒 AppData 容器根、140C 拒用户内容根，但 OneDrive 同步根
      （OneDrive/OneDriveConsumer/OneDriveCommercial 环境根与
      USERPROFILE 下 OneDrive）三面零覆盖——选作程序/数据/备份
      目录，文件散落同步根、账号库与 Key 同步上云、按需占位与
      同步冲突混入运行树，登记/marker 指同步根时卸载候选照常
      摆到 DelTree 确认前连带删整棵同步树且删除经同步传播到
      云端与其余设备。环境根缺失展开为空串不误拒。精确相等即
      危险；专用子目录（OneDrive\JarvisData 等）照常放行。 }
    SameDir(Full, ExpandConstant('{%OneDrive}')) or
    SameDir(Full, ExpandConstant('{%OneDriveConsumer}')) or
    SameDir(Full, ExpandConstant('{%OneDriveCommercial}')) or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\OneDrive') or
    { 开始菜单/启动 shell 根与 All Users 别名根精确同拒（第一百四十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI JarvisRejectSharedRootExact）：
      138C 拒 ProgramData 本身、139C 拒旧式 junction 别名、142C 拒
      OneDrive 同步根，但 profiles 根下 All Users（junction 即
      ProgramData 本身）与 Documents and Settings\All Users 别名拼写、
      用户/全用户 Start Menu/Programs/Startup 已知文件夹根本身三面零
      覆盖——选作程序/数据/备份目录，文件散落开始菜单整树、Startup 下
      可执行件每次登录自动运行、账号库与 Key 混进 shell 树，登记
      /marker 指 shell 根时卸载候选照常摆到 DelTree 确认前连带删全部
      开始菜单快捷方式与启动项。精确相等即危险；专用子目录
      （Programs\Jarvis、All Users\JarvisData 等）照常放行。 }
    SameDir(Full, ExtractFileDir(ExpandConstant('{%USERPROFILE}')) +
      '\All Users') or
    SameDir(Full, ExtractFileDrive(ExpandConstant('{win}')) +
      '\Documents and Settings\All Users') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Windows\Start Menu') or
    SameDir(Full, ExpandConstant('{userprograms}')) or
    SameDir(Full, ExpandConstant('{userstartup}')) or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\Start Menu') or
    SameDir(Full, ExpandConstant('{commonprograms}')) or
    SameDir(Full, ExpandConstant('{commonstartup}')) or
    { Public/全用户内容根精确同拒（第一百四十四批 C，同 zip PS1 两
      Assert 精确根集、NSI JarvisRejectSharedRootExact）：138C 拒
      %PUBLIC% 本身、140C 拒用户内容根、143C 拒 common Start Menu，
      但 %PUBLIC% 下 Desktop（全用户桌面）/Documents/Downloads/
      Pictures/Music/Videos 已知文件夹根本身三面零覆盖——选作程序
      /数据/备份目录，文件散落全用户共享内容树、账号库与 Key 对
      本机所有用户可读可写，登记/marker 指公共内容根时卸载候选
      照常摆到 DelTree 确认前连带删全用户桌面与共享媒体。精确相
      等即危险；专用子目录（Public\Documents\JarvisData 等）
      照常放行。 }
    SameDir(Full, ExpandConstant('{%PUBLIC}') + '\Desktop') or
    SameDir(Full, ExpandConstant('{%PUBLIC}') + '\Documents') or
    SameDir(Full, ExpandConstant('{%PUBLIC}') + '\Downloads') or
    SameDir(Full, ExpandConstant('{%PUBLIC}') + '\Pictures') or
    SameDir(Full, ExpandConstant('{%PUBLIC}') + '\Music') or
    SameDir(Full, ExpandConstant('{%PUBLIC}') + '\Videos') or
    { 用户已知文件夹剩余根精确同拒（第一百四十五批 C，同 zip PS1 两
      Assert 精确根集、NSI JarvisRejectSharedRootExact）：124C/125C
      拒 profile/Documents/Desktop/AppData 根、140C 拒 Downloads/
      Pictures/Music/Videos、144C 拒 Public 六子根，但 (%USERPROFILE)
      下 Contacts/Favorites/Links/Saved Games/Searches/3D Objects
      已知文件夹剩余根本身三面零覆盖——选作程序/数据/备份目录，
      文件散落联系人/收藏夹/存档整树、账号库与 Key 混进用户内容，
      登记/marker 指剩余根时卸载候选照常摆到 DelTree 确认前连带
      删全部联系人、收藏夹与游戏存档。精确相等即危险；专用子目录
      （Favorites\JarvisData 等）照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') + '\Contacts') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') + '\Favorites') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') + '\Links') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') + '\Saved Games') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') + '\Searches') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') + '\3D Objects') or
    { shell状态根精确同拒（第一百四十六批 C，同 zip PS1 两
      Assert 精确根集、NSI JarvisRejectSharedRootExact）：143C
      拒开始菜单/启动 shell 根、145C 拒已知文件夹剩余根，但漫游
      shell 状态已知文件夹根 (userappdata) 下 Microsoft\Windows\
      SendTo/Recent/Templates/Network Shortcuts/Printer Shortcuts、
      Microsoft\Internet Explorer\Quick Launch 与全用户
      (commonappdata)\Microsoft\Windows\Templates 本身三面零
      覆盖——选作程序/数据/备份目录，文件散落发送到/最近文档/
      模板/网络与打印机快捷方式/快速启动整树、账号库与 Key 混进
      漫游 shell 状态，登记/marker 指状态根时卸载候选照常摆到
      DelTree 确认前连带删全部最近文档快捷方式、模板、发送到
      目标与任务栏固定项。精确相等即危险；专用子目录
      （SendTo\JarvisData 等）照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Windows\SendTo') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Windows\Recent') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Windows\Templates') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Windows\Network Shortcuts') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Windows\Printer Shortcuts') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Internet Explorer\Quick Launch') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\Templates') or
    { 本地shell缓存根精确同拒（第一百四十七批 C，同 zip PS1 两
      Assert 精确根集、NSI JarvisRejectSharedRootExact）：146C
      拒漫游 shell 状态根、143C 拒开始菜单根，但本地 shell/浏
      览器缓存已知文件夹根 (localappdata) 下 Microsoft\Windows\
      INetCache/INetCookies/History/WebCache/Explorer/
      Temporary Internet Files 与漫游 (userappdata)\Microsoft\
      Windows\Cookies 本身三面零覆盖——选作程序/数据/备份目
      录，文件散落浏览器缓存/历史/cookies/缩略图缓存整树、账
      号库与 Key 落在磁盘清理与缓存清除例行清空的树里，登记/
      marker 指缓存根时卸载候选照常摆到 DelTree 确认前连带删
      全部浏览历史、cookies 与缓存。精确相等即危险；专用子目
      录（INetCache\JarvisData 等）照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\INetCache') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\INetCookies') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\History') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\WebCache') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\Explorer') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\Temporary Internet Files') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Windows\Cookies') or
    { per-user应用容器根精确同拒（第一百五十批 C，同 zip PS1 两
      Assert 精确根集、NSI JarvisRejectSharedRootExact）：147C
      拒本地 shell 缓存根、124C/125C 拒 LOCALAPPDATA 本身，但其
      下 per-user 应用容器根 Programs（per-user 版 Program
      Files、默认回退程序目录的父目录）/Packages（MSIX/UWP
      per-user 包数据容器）/Microsoft\WindowsApps（应用执行
      别名根）本身三面零覆盖——选作程序/数据/备份目录，文件散
      落全部 per-user 应用与 Store 包数据整树，登记/marker 指
      容器根时卸载候选照常摆到 DelTree 确认前连带删全部
      per-user 程序与包数据。精确相等即危险；专用子目录
      （Programs\Jarvis 默认回退、Packages\JarvisData 等）
      照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Programs') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Packages') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\WindowsApps') or
    { Microsoft厂商容器根精确同拒（第一百五十一批 C，同 zip
      PS1 两 Assert 精确根集、NSI JarvisRejectSharedRootExact）：
      历批拒厂商容器下的 shell 根（开始菜单143C、shell状态
      146C、本地shell缓存147C、WindowsApps150C）与 AppData/
      ProgramData 容器本身，但 Microsoft厂商容器根
      %APPDATA%\Microsoft（漫游）/%LOCALAPPDATA%\Microsoft
      （本地）/%ProgramData%\Microsoft（全用户）本身三面
      零覆盖——选作程序/数据/备份目录，文件散落 Office/
      Teams/Edge/shell 状态等全部 Microsoft 应用数据整树，
      登记/marker 指容器根时卸载候选照常摆到 DelTree 确认前
      连带删全部。精确相等即危险；专用子目录
      （Microsoft\JarvisData）照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft') or
    { Windows凭据密钥库根精确同拒（第一百五十二批 C，同 zip
      PS1 两 Assert 精确根集、NSI JarvisRejectSharedRootExact）：
      151C 拒 Microsoft厂商容器根本身，但其下凭据密钥库根
      %APPDATA%\Microsoft\Credentials 与
      %LOCALAPPDATA%\Microsoft\Credentials（凭据管理器）、
      %APPDATA%\Microsoft\Protect（DPAPI 主密钥）、
      %APPDATA%\Microsoft\Crypto 与
      %ProgramData%\Microsoft\Crypto（RSA/DSS 用户与机器
      密钥）、%LOCALAPPDATA%\Microsoft\Vault 与
      %ProgramData%\Microsoft\Vault（Windows Vault）本身
      三面零覆盖——选作程序/数据/备份目录，文件散落凭据/
      密钥库，登记/marker 指库根时卸载候选照常摆到 DelTree
      确认前连带删全部保存凭据、DPAPI 主密钥与机器密钥，
      加密数据再无恢复路径。精确相等即危险；专用子目录
      （Credentials\JarvisData）照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Credentials') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Credentials') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Protect') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Crypto') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Vault') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Vault') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Crypto') or
    { 证书/CNG密钥库根精确同拒（第一百五十三批 C，同 zip
      PS1 两 Assert 精确根集、NSI JarvisRejectSharedRootExact）：
      152C 拒凭据密钥库根七处，但证书库根
      %APPDATA%\Microsoft\SystemCertificates、
      %LOCALAPPDATA%\Microsoft\SystemCertificates、
      %ProgramData%\Microsoft\SystemCertificates 与 CNG 用户
      密钥根 %LOCALAPPDATA%\Microsoft\Crypto（152C 只覆盖
      Roaming/ProgramData Crypto，漏 Local 变体）本身三面
      零覆盖——选作程序/数据/备份目录，文件散落证书/CNG
      密钥库，登记/marker 指库根时卸载候选照常摆到 DelTree
      确认前连带删用户/机器证书与 CNG 私钥，签名/加密数据
      再无恢复。精确相等即危险；专用子目录
      （SystemCertificates\JarvisData）照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\SystemCertificates') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\SystemCertificates') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\SystemCertificates') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Crypto') or
    { 安装包缓存根精确同拒（第一百五十四批 C，同 zip
      PS1 两 Assert 精确根集、NSI JarvisRejectSharedRootExact）：
      153C 拒证书/CNG 密钥库根，但 Burn/WiX 安装包缓存根
      %ProgramData%\Package Cache（全用户）与
      %LOCALAPPDATA%\Package Cache（per-user）本身三面
      零覆盖——选作程序/数据/备份目录，文件散落缓存整树，
      登记/marker 指缓存根时卸载候选照常摆到 DelTree
      确认前连带删全部 Burn 应用修复/修改/卸载所需的缓存
      安装包，无关应用修复卸载随之断裂。精确相等即危险；
      专用子目录（Package Cache\JarvisData）照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Package Cache') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Package Cache') or
    { 崩溃转储根精确同拒（第一百五十五批 C，同 zip
      PS1 两 Assert 精确根集、NSI JarvisRejectSharedRootExact）：
      154C 拒安装包缓存根，但崩溃转储/错误报告根
      %LOCALAPPDATA%\CrashDumps（per-user 应用崩溃转储）、
      %LOCALAPPDATA%\Microsoft\Windows\WER（per-user
      错误报告）与 %ProgramData%\Microsoft\Windows\WER
      （全用户错误报告）本身三面零覆盖——选作程序/数据/
      备份目录，文件散落进程内存转储与错误报告整树，
      磁盘清理/WER 清理例行处置，登记/marker 指转储根时
      卸载候选照常摆到 DelTree 确认前连带删全部转储与
      报告。精确相等即危险；专用子目录
      （CrashDumps\JarvisData、WER\JarvisData）与普通
      同名目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\CrashDumps') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\WER') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\WER') or
    { 身份令牌缓存根精确同拒（第一百五十六批 C，同 zip
      PS1 两 Assert 精确根集、NSI JarvisRejectSharedRootExact）：
      155C 拒崩溃转储根、152C/153C 拒凭据/证书/CNG 密钥库
      根，但身份令牌缓存根
      %LOCALAPPDATA%\Microsoft\TokenBroker（WAM 令牌代理
      缓存）、%LOCALAPPDATA%\Microsoft\IdentityCache
      （Azure AD 身份缓存）与
      %LOCALAPPDATA%\Microsoft\OneAuth（OneAuth 账号缓存）
      本身三面零覆盖——选作程序/数据/备份目录，文件散落
      登录令牌缓存整树，登记/marker 指缓存根时卸载候选
      照常摆到 DelTree 确认前连带删全部 Microsoft/工作
      账号登录令牌与身份缓存，全应用被迫重新登录、条件
      访问状态丢失。精确相等即危险；专用子目录
      （TokenBroker\JarvisData、OneAuth\JarvisData）与
      普通同名目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\TokenBroker') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\IdentityCache') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\OneAuth') or
    { 全用户系统服务数据根精确同拒（第一百五十七批 C，同 zip
      PS1 两 Assert 精确根集、NSI JarvisRejectSharedRootExact）：
      %ProgramData%\Microsoft\Ngc（Hello PIN 容器）、
      %ProgramData%\Microsoft\Windows Defender（定义/隔离区）
      与 %ProgramData%\Microsoft\Search（搜索索引）本身三面
      零覆盖——卸载递归删连带删 PIN 容器/隔离区/索引。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Ngc') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows Defender') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Search') or
    { Windows更新编排/下载队列根精确同拒（第一百五十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%ProgramData%\USOShared
      （更新编排共享状态）、%ProgramData%\USOPrivate（更新
      存储）与 %ProgramData%\Microsoft\Network\Downloader
      （BITS 传输队列）本身三面零覆盖——卸载递归删连带删
      更新编排状态/已下载更新存储/BITS 队列，Windows 更新
      与后台下载断裂。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\USOShared') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\USOPrivate') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Network\Downloader') or
    { 网络连接配置文件根精确同拒（第一百五十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%ProgramData%\Microsoft\
      Wlansvc（Wi-Fi 配置文件）、\Microsoft\WwanSvc（移动
      宽带配置文件）、\Microsoft\Network\Connections（全
      用户 RAS/VPN 电话簿）与 %APPDATA%\Microsoft\Network\
      Connections（当前用户 RAS/VPN 电话簿）本身三面零
      覆盖——卸载递归删连带删保存的 Wi-Fi/移动宽带配置
      文件与 RAS/VPN 电话簿，网络连接断裂。精确相等即
      危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Wlansvc') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\WwanSvc') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Network\Connections') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Network\Connections') or
    { 系统状态数据库根精确同拒（第一百六十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%ProgramData%\Microsoft\
      Windows\AppRepository（应用部署 StateRepository）、
      \Microsoft\Windows\CapabilityAccessManager（隐私能力
      授权同意数据库）、%LOCALAPPDATA%\Microsoft\Windows\
      CloudStore（shell/设置 CloudStore）与 %LOCALAPPDATA%\
      ConnectedDevicesPlatform（活动历史/CDP 缓存）本身三面
      零覆盖——卸载递归删连带删应用部署状态、能力授权记录、
      shell 设置状态与活动历史，Store/应用部署与隐私授权
      状态断裂。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\AppRepository') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\CapabilityAccessManager') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\CloudStore') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\ConnectedDevicesPlatform') or
    { 系统交付与安全状态根精确同拒（第一百六十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%ProgramData%\Microsoft\
      Windows\DeliveryOptimization（传递优化更新缓存）、
      \Microsoft\Provisioning（配置包）、\Microsoft\
      Diagnosis（诊断数据/DiagTrack ETL 日志）与
      \Microsoft\Windows Security（Windows 安全中心状态）
      本身三面零覆盖——卸载递归删连带删更新交付缓存、
      已应用配置包、诊断数据与安全中心状态，更新交付、
      设备配置与安全状态断裂。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\DeliveryOptimization') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Provisioning') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Diagnosis') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows Security') or
    { 系统策略与设备状态根精确同拒（第一百六十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%ProgramData%\Microsoft\
      Group Policy（已应用组策略缓存）、\Microsoft\Windows\
      Maps（离线地图）、\Microsoft\Windows\
      DeviceMetadataStore（设备元数据包）与 \Microsoft\
      Windows\Hyper-V（Hyper-V 虚拟机配置）本身三面零
      覆盖——卸载递归删连带删已应用策略、离线地图、设备
      元数据与虚拟机配置，策略应用、地图、设备呈现与
      虚拟化断裂。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Group Policy') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\Maps') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\DeviceMetadataStore') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\Hyper-V') or
    { 系统容器与外壳内容根精确同拒（第一百六十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%ProgramData%\Microsoft\
      Windows\Containers（Windows 容器与 Sandbox 基础镜像/
      状态）、\Microsoft\Windows\GameExplorer（游戏资源
      管理器元数据/封面）、\Microsoft\Windows\Ringtones
      （系统铃声）与 \Microsoft\Windows\RetailDemo（零售
      演示内容/状态）本身三面零覆盖——卸载递归删连带删容器
      镜像/状态、游戏元数据、系统铃声与零售演示内容，容器/
      Sandbox、游戏资源管理器、铃声与零售演示状态断裂。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\Containers') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\GameExplorer') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\Ringtones') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\RetailDemo') or
    { 每用户外壳状态根精确同拒（第一百六十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%LOCALAPPDATA%\Microsoft\
      Windows\Fonts（每用户字体）、\Microsoft\Windows\
      Notifications（通知数据库）、\Microsoft\Windows\
      Clipboard（剪贴板历史）与 \Microsoft\Windows\Themes
      （每用户主题）本身三面零覆盖——卸载递归删连带删每用户
      字体、通知历史、剪贴板历史与主题，字体、通知、剪贴板
      与主题状态断裂。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\Fonts') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\Notifications') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\Clipboard') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\Themes') or
    { 每用户外壳库与账户同步根精确同拒（第一百六十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Microsoft\
      Windows\Libraries（库定义）、\Microsoft\Windows\
      AccountPictures（账户头像）、%LOCALAPPDATA%\Microsoft\
      Windows\SettingSync（设置同步状态）与 \Microsoft\
      Windows\Application Shortcuts（应用快捷方式）本身
      三面零覆盖——卸载递归删连带删库定义、账户头像、设置
      同步状态与应用快捷方式，库、头像、同步与快捷方式
      状态断裂。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Windows\Libraries') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Windows\AccountPictures') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\SettingSync') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\Application Shortcuts') or
    { 浏览器配置文件根精确同拒（第一百六十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%LOCALAPPDATA%\Microsoft\
      Edge\User Data（Edge 全部配置文件）、%LOCALAPPDATA%\
      Google\Chrome\User Data（Chrome 全部配置文件）、
      %APPDATA%\Mozilla\Firefox\Profiles（Firefox 漫游
      配置文件）与 %LOCALAPPDATA%\Mozilla\Firefox\Profiles
      （Firefox 本地缓存配置文件）本身三面零覆盖——卸载
      递归删连带删全部浏览器配置文件、保存的密码、历史与
      会话，浏览器状态断裂。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Edge\User Data') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Google\Chrome\User Data') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Mozilla\Firefox\Profiles') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Mozilla\Firefox\Profiles') or
    { 邮件客户端配置文件根精确同拒（第一百六十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Microsoft\
      Outlook（Outlook 漫游配置文件与签名/规则）、
      %LOCALAPPDATA%\Microsoft\Outlook（Outlook 本地
      OST/PST 数据文件）、%APPDATA%\Thunderbird\Profiles
      （Thunderbird 漫游配置文件）与 %LOCALAPPDATA%\
      Thunderbird\Profiles（Thunderbird 本地缓存配置
      文件）本身三面零覆盖——卸载递归删连带删全部邮件
      账户配置、本地邮件数据与地址簿，邮件状态断裂。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Outlook') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Outlook') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Thunderbird\Profiles') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Thunderbird\Profiles') or
    { 即时通讯/协作客户端配置文件根精确同拒（第一百六十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Microsoft\
      Teams（Teams 经典版漫游配置文件与本地缓存）、
      %APPDATA%\Slack（Slack 工作区配置与缓存）、
      %APPDATA%\discord（Discord 账户配置与缓存）与
      %APPDATA%\Zoom（Zoom 会议配置与录制设置）本身三面
      零覆盖——卸载递归删连带删全部协作账户配置、聊天缓存
      与会议设置，协作状态断裂。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Teams') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Slack') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\discord') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Zoom') or
    { 开发工具/IDE 配置文件根精确同拒（第一百六十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Code（VS Code
      用户设置、工作区存储与扩展状态）、%APPDATA%\Cursor
      （Cursor 编辑器配置文件与工作区状态）、
      %APPDATA%\JetBrains（JetBrains IDE 漫游配置）与
      %LOCALAPPDATA%\JetBrains（JetBrains 本地缓存与索引）
      本身三面零覆盖——卸载递归删连带删全部编辑器/IDE
      配置文件、工作区状态与索引，开发环境断裂。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Code') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Cursor') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\JetBrains') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\JetBrains') or
    { 密码管理器保险库根精确同拒（第一百七十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%LOCALAPPDATA%\1Password
      （1Password 本地保险库数据库）、%APPDATA%\1Password
      （1Password 应用设置）、%APPDATA%\Bitwarden
      （Bitwarden data.json 保险库）与
      %APPDATA%\KeePassXC（KeePassXC 配置与最近数据库/
      密钥文件引用）本身三面零覆盖——卸载递归删连带删
      本地保险库与解锁配置，凭据再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\1Password') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\1Password') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Bitwarden') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\KeePassXC') or
    { 开发凭证根精确同拒（第一百七十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.ssh
      （OpenSSH 私钥/config/known_hosts）、
      %APPDATA%\gnupg（GnuPG/Gpg4win 私钥与信任库）、
      %USERPROFILE%\.aws（AWS config/credentials）与
      %USERPROFILE%\.kube（kubeconfig 集群凭证/token）
      本身三面零覆盖——卸载递归删连带删 SSH/GPG 私钥
      与云/集群凭证，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.ssh') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\gnupg') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.aws') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.kube') or
    { 云/容器凭证根精确同拒（第一百七十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.azure
      （Azure CLI 账户配置/MSAL token 缓存/服务主体
      条目）、%APPDATA%\gcloud（Google Cloud CLI
      配置/凭据/ADC）、%USERPROFILE%\.docker（Docker
      config.json 镜像仓库认证与凭据助手设置）与
      %APPDATA%\terraform.d（Terraform
      credentials.tfrc.json HCP/Terraform Enterprise
      token 与插件）本身三面零覆盖——卸载递归删连带
      删云/仓库/基础设施 token，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.azure') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\gcloud') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.docker') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\terraform.d') or
    { 包注册表凭证根精确同拒（第一百七十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\GitHub CLI
      （gh hosts.yml/config.yml 账户与 token 条目）、
      %USERPROFILE%\.cargo（Cargo credentials.toml
      注册表 token 与 bin）、%USERPROFILE%\.m2（Maven
      settings.xml 服务器凭证/settings-security.xml
      主密码/本地仓库）与 %APPDATA%\NuGet
      （NuGet.Config 包源凭证）本身三面零覆盖——卸载
      递归删连带删注册表/GitHub token，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GitHub CLI') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.cargo') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.m2') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\NuGet') or
    { 开发工具链家目录根精确同拒（第一百七十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.gradle
      （Gradle gradle.properties 凭证/签名属性、wrapper
      发行版、缓存与 daemon）、%USERPROFILE%\.nuget
      （NuGet 全局包文件夹 packages/http-cache，与
      %APPDATA%\NuGet 配置根不同）、
      %USERPROFILE%\.rustup（rustup 工具链与
      settings.toml，与 .cargo 不同）与
      %USERPROFILE%\.android（adbkey 私钥、
      debug.keystore 与 AVD）本身三面零覆盖——卸载
      递归删连带删工具链、签名/adb 密钥与凭证属性，
      再无恢复。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.gradle') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.nuget') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.rustup') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.android') or
    { 运行时版本管理根精确同拒（第一百七十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.bun
      （Bun bin 与 install/cache 全局包）、
      %LOCALAPPDATA%\Volta（Volta Windows 家目录：
      tools/image 的 Node/npm/yarn 工具链、bin shims
      与用户默认工具链，与 Unix 的 .volta 不同）、
      %USERPROFILE%\.pyenv（pyenv-win 的
      pyenv-win/versions Python 安装与 bin/shims）与
      %USERPROFILE%\.dotnet（tools 全局工具与用户级
      .NET 状态）本身三面零覆盖——卸载递归删连带删
      运行时、shims 与全局工具，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.bun') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Volta') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.pyenv') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.dotnet') or
    { 包管理器全局家目录根精确同拒（第一百七十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Composer
      （Composer Windows 家目录：auth.json 仓库凭证、
      全局 config 与 vendor/bin）、%APPDATA%\npm
      （npm Windows 全局 prefix：node_modules 全局包
      与命令 shims）、%LOCALAPPDATA%\pnpm
      （PNPM_HOME：pnpm 本体、全局包、shims 与
      store）与 %USERPROFILE%\.gem（RubyGems
      credentials API key 与用户 gems）本身三面
      零覆盖——卸载递归删连带删全局包、shims 与
      注册表凭证，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Composer') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\npm') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\pnpm') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.gem') or
    { AI助手与本地模型家目录根精确同拒（第一百七十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.claude
      （Claude Code 家目录：settings、会话历史、
      skills/plugins 与登录状态）、%USERPROFILE%\.codex
      （Codex 家目录：config.toml、auth.json 凭证、
      history 与 logs）、%USERPROFILE%\.cursor
      （Cursor 用户家目录：扩展与 MCP 配置）与
      %USERPROFILE%\.ollama（Ollama 家目录：已下载
      本地模型 blobs 与 manifests）本身三面零覆盖——
      卸载递归删连带删登录状态、会话历史、扩展与
      数 GB 已下载模型，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.claude') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.codex') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.cursor') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.ollama') or
    { 编辑器扩展家目录根精确同拒（第一百七十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.vscode
      （VS Code 用户家目录：已装扩展）、
      %USERPROFILE%\.windsurf（Windsurf 用户家目录：
      扩展）、%USERPROFILE%\.trae（Trae 用户家目录：
      扩展）与 %USERPROFILE%\.eclipse（Eclipse 用户
      家目录：p2 pool 与 plugins）本身三面零覆盖——
      卸载递归删连带删全部已装扩展与插件，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.vscode') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.windsurf') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.trae') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.eclipse') or
    { 跨平台工具家目录根精确同拒（第一百七十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.config
      （多款跨平台 CLI/终端工具的配置根）、
      %USERPROFILE%\.local（本地数据/状态/bin 根）、
      %USERPROFILE%\.cache（跨平台工具缓存根）与
      %USERPROFILE%\.deno（Deno 家目录：bin 与模块
      缓存）本身三面零覆盖——卸载递归删连带删全部
      跨平台工具配置、本地数据、缓存与 Deno
      运行时/模块缓存，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.config') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.local') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.cache') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.deno') or
    { 基础设施工具家目录根精确同拒（第一百八十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.minikube
      （本地 Kubernetes 集群/证书/配置）、
      %USERPROFILE%\.vagrant.d（Vagrant boxes/密钥/
      机器状态）、%USERPROFILE%\.ansible（Ansible
      roles/collections/配置）与
      %USERPROFILE%\.terraform.d（Terraform 插件缓存
      与凭证文件）本身三面零覆盖——卸载递归删连带删
      本地集群、虚拟机镜像与状态、自动化资产、插件
      缓存与凭证，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.minikube') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.vagrant.d') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.ansible') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.terraform.d') or
    { 部署平台工具家目录根精确同拒（第一百八十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.pulumi
      （Pulumi 凭证/stack 状态/插件）、
      %USERPROFILE%\.fly（Fly.io CLI 配置与登录态）、
      %USERPROFILE%\.wrangler（Cloudflare Wrangler
      配置/登录态/缓存）与 %USERPROFILE%\.supabase
      （Supabase CLI 配置与访问令牌）本身三面零覆盖
      ——卸载递归删连带删部署凭证、stack 状态、平台
      配置与缓存，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.pulumi') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.fly') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.wrangler') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.supabase') or
    { 云厂商 CLI 凭证根精确同拒（第一百八十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.oci
      （Oracle Cloud CLI 配置与 API 签名私钥）、
      %USERPROFILE%\.aliyun（Alibaba Cloud CLI
      config.json AccessKey）、%USERPROFILE%\.tccli
      （Tencent Cloud CLI default.credential
      SecretId/SecretKey）与 %USERPROFILE%\.hcloud
      （Huawei Cloud KooCLI config.json 加密 AK/SK）
      本身三面零覆盖——卸载递归删连带删云厂商凭证
      与 CLI 配置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.oci') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.aliyun') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.tccli') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.hcloud') or
    { AI 编程助手家目录根精确同拒（第一百八十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.gemini
      （Gemini CLI settings.json、oauth_creds.json 与
      .env API Key）、%USERPROFILE%\.continue
      （Continue config.yaml 与 .env secrets）、
      %USERPROFILE%\.codeium（Codeium / Windsurf
      windsurf\mcp_config.json 与登录状态）与
      %USERPROFILE%\.augment（Augment Auggie CLI
      settings.json 与 session.json 登录会话）本身
      三面零覆盖——卸载递归删连带删 AI 助手凭证与
      配置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.gemini') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.continue') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.codeium') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.augment') or
    { 同步与远程接入配置根精确同拒（第一百八十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\OpenVPN
      （OpenVPN GUI 每用户 config\*.ovpn 与证书/密钥）、
      %LOCALAPPDATA%\Syncthing（config.xml 与
      cert.pem/key.pem 设备身份）、%APPDATA%\rclone
      （rclone.conf 云存储令牌/密码）与 %APPDATA%\kopia
      （repository.config 备份仓库连接配置）本身
      三面零覆盖——卸载递归删连带删 VPN、同步、
      云存储与备份凭证与配置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\OpenVPN') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Syncthing') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\rclone') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\kopia') or
    { 笔记与学习数据根精确同拒（第一百八十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\obsidian
      （Obsidian 全局设置与 vault 清单 obsidian.json）、
      %USERPROFILE%\.config\joplin-desktop（Joplin
      profile，database.sqlite 全部笔记与 resources
      附件）、%USERPROFILE%\.logseq（Logseq 插件与
      设置）与 %APPDATA%\Anki2（Anki collection
      牌组、媒体与备份）本身三面零覆盖——卸载递归删
      连带删笔记、学习牌组与应用配置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\obsidian') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.config\joplin-desktop') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.logseq') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Anki2') or
    { 设计与创作工具数据根精确同拒（第一百八十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\GIMP
      （GIMP 各版本配置、笔刷、脚本与插件）、
      %APPDATA%\inkscape（Inkscape 偏好、扩展与
      模板）、%APPDATA%\krita（Krita 资源库：笔刷、
      预设与 resourcecache.sqlite）与
      %APPDATA%\Blender Foundation（Blender 各版本
      配置、脚本、预设与 startup/userpref blend
      文件）本身三面零覆盖——卸载递归删连带删创作
      工具配置、笔刷、预设与扩展，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GIMP') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\inkscape') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\krita') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Blender Foundation') or
    { 音视频工具数据根精确同拒（第一百八十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\audacity
      （Audacity audacity.cfg、pluginregistry/
      pluginsettings 与 Plug-Ins）、
      %APPDATA%\obs-studio（OBS Studio 配置档、
      场景集合、plugin_config 与日志）、
      %APPDATA%\HandBrake（HandBrake 配置数据与
      自定义预设）与 %APPDATA%\vlc（VLC vlcrc
      偏好、热键与 vlc-qt-interface.ini）本身三面
      零覆盖——卸载递归删连带删音视频工具配置、
      配置档、场景、预设与插件，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\audacity') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\obs-studio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\HandBrake') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\vlc') or
    { 文档与阅读工具数据根精确同拒（第一百八十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\LibreOffice
      （LibreOffice 4\user 配置档：扩展、自定义词典
      与模板）、%APPDATA%\Adobe（Adobe 各产品偏好与
      Acrobat DC 自定义图章）、%LOCALAPPDATA%\SumatraPDF
      （SumatraPDF-settings.txt 设置与缩略图缓存，亦为
      每用户默认安装目录）与 %APPDATA%\Zotero
      （Zotero\Profiles 配置档偏好与扩展）本身三面
      零覆盖——卸载递归删连带删文档与阅读工具配置档、
      偏好、图章与扩展，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\LibreOffice') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Adobe') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\SumatraPDF') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Zotero') or
    { 笔记与写作工具数据根精确同拒（第一百八十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Notion
      （Notion 桌面版会话、离线缓存与偏好）、
      %APPDATA%\Evernote（Evernote 本地笔记数据库）、
      %APPDATA%\Typora（Typora settings.toml 设置、
      themes 主题、templates 模板与 snippets）与
      %APPDATA%\calibre（calibre 配置目录：
      customize.py.json、gui.json 与 plugins 插件）
      本身三面零覆盖——卸载递归删连带删笔记与写作
      工具本地数据库、会话、设置、主题、模板与
      插件，再无恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Notion') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Evernote') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Typora') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\calibre') or
    { 通讯与媒体工具数据根精确同拒（第一百九十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Telegram Desktop
      （Telegram Desktop tdata 会话、缓存与设置）、
      %APPDATA%\Signal（Signal 本地消息数据库、附件
      与配置）、%APPDATA%\Element（Element 会话、
      加密存储与偏好）与 %APPDATA%\Spotify
      （Spotify prefs、缓存与本地状态）本身三面
      零覆盖——卸载递归删连带删通讯与媒体工具会话、
      本地数据库、附件、设置与缓存，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Telegram Desktop') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Signal') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Element') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Spotify') or
    { 下载客户端数据根精确同拒（第一百九十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\qBittorrent
      （qBittorrent.ini 设置与 RSS）、
      %APPDATA%\uTorrent（settings.dat、resume.dat、
      dht.dat、rss.dat 与已载 .torrent 文件）、
      %APPDATA%\BitTorrent（settings.dat、resume.dat、
      dht.dat 与 rss.dat）与 %APPDATA%\deluge
      （core.conf、auth、state 内 .torrent 文件与
      plugins）本身三面零覆盖——卸载递归删连带删下载
      客户端设置、续传状态、种子元数据与插件，再无
      恢复。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\qBittorrent') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\uTorrent') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\BitTorrent') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\deluge') or
    { 媒体播放器数据根精确同拒（第一百九十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\foobar2000
      （配置、播放列表与媒体库）、%APPDATA%\Kodi
      （userdata 设置、插件与数据库）、
      %APPDATA%\mpv（mpv.conf 与续播记录）与
      %APPDATA%\AIMP（设置与播放列表）本身三面零
      覆盖——卸载递归删连带删媒体播放器设置、播放
      列表、媒体库数据与续播状态，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\foobar2000') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Kodi') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\mpv') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\AIMP') or
    { 文件管理器数据根精确同拒（第一百九十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\GHISLER
      （Total Commander 配置与插件设置）、%APPDATA%\XYplorer
      （配置、目录与会话状态）、
      %APPDATA%\doublecmd（Double Commander 配置与历史）与
      %APPDATA%\GPSoftware（Directory Opus 配置树）本身三面零
      覆盖——卸载递归删连带删文件管理器设置、目录、
      历史与会话状态，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GHISLER') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\XYplorer') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\doublecmd') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GPSoftware') or
    { 压缩工具数据根精确同拒（第一百九十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\WinRAR
      （配置、主题与注册密钥）、%APPDATA%\PeaZip
      （配置与书签）、
      %APPDATA%\Bandizip（配置与历史）与
      %APPDATA%\IZArc（配置与收藏）本身三面零
      覆盖——卸载递归删连带删压缩工具设置、书签、
      历史与注册数据，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\WinRAR') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PeaZip') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Bandizip') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\IZArc') or
    { 桌面效率工具数据根精确同拒（第一百九十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Everything
      （搜索索引与配置）、%APPDATA%\Listary
      （启动器配置与历史）、
      %APPDATA%\Ditto（剪贴板历史数据库）与
      %APPDATA%\Greenshot（截图配置与历史）本身三面零
      覆盖——卸载递归删连带删搜索索引、启动器与截图
      历史及剪贴板历史数据库，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Everything') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Listary') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Ditto') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Greenshot') or
    { 远程连接工具数据根精确同拒（第一百九十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\FileZilla
      （站点管理器条目、最近服务器与设置）、
      %APPDATA%\Cyberduck（书签、历史与连接配置）、
      %APPDATA%\mRemoteNG（连接树 confCons.xml 与已存
      凭据）与 %APPDATA%\Termius（主机、密钥、身份与
      片段库）本身三面零覆盖——卸载递归删连带删已存
      站点、书签、连接树与主机密钥库，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\FileZilla') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Cyberduck') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\mRemoteNG') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Termius') or
    { 切片工具数据根精确同拒（第一百九十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\PrusaSlicer
      （打印机、耗材与打印预设及快照）、
      %APPDATA%\BambuStudio（用户预设与
      BambuStudio.conf）、%APPDATA%\OrcaSlicer（用户
      预设与 OrcaSlicer.conf）与 %APPDATA%\cura
      （UltiMaker Cura 按版本配置、材料与质量预设）
      本身三面零覆盖——卸载递归删连带删调校好的
      打印机、耗材与工艺预设，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PrusaSlicer') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\BambuStudio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\OrcaSlicer') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\cura') or
    { 音频制作工具数据根精确同拒（第一百九十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\REAPER
      （配置、FX 链、键位与模板）、
      %APPDATA%\Ableton（Live 各版本偏好、模板与
      撤销历史）、%APPDATA%\Steinberg（Cubase 等
      程序设置与预设）与 %APPDATA%\PreSonus
      （Studio One 各版本设置与许可）本身三面
      零覆盖——卸载递归删连带删调校好的音频/MIDI
      设置、预设与模板，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\REAPER') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Ableton') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Steinberg') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PreSonus') or
    { 工程设计工具数据根精确同拒（第一百九十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\FreeCAD
      （user.cfg/system.cfg、宏与工作台）、
      %APPDATA%\QGIS（QGIS3 用户配置档、插件、模板
      与处理模型）、%APPDATA%\SketchUp（各版本模板、
      材质、样式、组件与插件）与 %APPDATA%\kicad
      （各版本设置与全局符号/封装库表）本身三面
      零覆盖——卸载递归删连带删调校好的设计设置、
      配置档、模板与库表，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\FreeCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\QGIS') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SketchUp') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\kicad') or
    { 数据库工具数据根精确同拒（第二百批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\DBeaverData
      （DBeaver 工作区：项目连接配置、脚本、图与
      驱动）、%APPDATA%\pgAdmin（pgadmin4.db 服务器
      登记/设置与日志）、%APPDATA%\MongoDB Compass
      （收藏连接、查询历史与保存聚合）与
      %APPDATA%\HeidiSQL（tabs.ini 标签恢复、Backups
      与 Sessionlogs）本身三面零覆盖——卸载递归删
      连带删数据库连接配置、脚本与查询历史，再无
      恢复。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\DBeaverData') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\pgAdmin') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\MongoDB Compass') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\HeidiSQL') or
    { API 测试工具数据根精确同拒（第二百零一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Postman
      （集合、工作区与请求历史）、%APPDATA%\Insomnia
      （工作区、请求集合与环境配置）、
      %APPDATA%\Apifox（项目、接口集合与环境配置）与
      %APPDATA%\Bruno（集合偏好、请求历史与环境配置）
      本身三面零覆盖——卸载递归删连带删接口集合、
      环境配置与请求历史，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Postman') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Insomnia') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Apifox') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Bruno') or
    { 文本编辑器工具数据根精确同拒（第二百零二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Notepad++
      （配置、插件与未保存会话备份）、
      %APPDATA%\Sublime Text（设置、包与会话状态）、
      %APPDATA%\Atom（配置、包与项目状态）与
      %APPDATA%\Brackets（扩展、偏好与项目状态）
      本身三面零覆盖——卸载递归删连带删编辑器配置、
      插件扩展与未保存会话备份，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Notepad++') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Sublime Text') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Atom') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Brackets') or
    { 远程桌面工具数据根精确同拒（第二百零三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\AnyDesk
      （身份、地址簿与会话设置）、
      %APPDATA%\TeamViewer（伙伴列表、连接日志与设置）、
      %APPDATA%\RustDesk（配置、地址簿与会话状态）与
      %APPDATA%\Splashtop（账号/设备与连接设置）
      本身三面零覆盖——卸载递归删连带删远程身份、
      地址簿与会话设置，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\AnyDesk') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\TeamViewer') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\RustDesk') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Splashtop') or
    { 密码保险库数据根精确同拒（第二百零四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\LastPass
      （保险库缓存、账号与会话状态）、
      %APPDATA%\Dashlane（保险库数据、设备注册与设置）、
      %APPDATA%\NordPass（保险库数据与账号设置）与
      %APPDATA%\RoboForm（密码卡、身份与设置）
      本身三面零覆盖——卸载递归删连带删保险库缓存、
      账号状态与设置，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\LastPass') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Dashlane') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\NordPass') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\RoboForm') or
    { 加密货币钱包数据根精确同拒（第二百零五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Exodus
      （加密钱包、资产与账号状态）、
      %APPDATA%\Electrum（钱包文件、密钥与设置）、
      %APPDATA%\Ledger Live（账户、设备与设置）与
      %APPDATA%\Sparrow（钱包、密钥库与设置）
      本身三面零覆盖——卸载递归删连带删钱包文件、
      密钥与账户状态，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Exodus') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Electrum') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Ledger Live') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Sparrow') or
    { VPN客户端数据根精确同拒（第二百零六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Mullvad VPN（守护进程设置与
      gui_settings.json）、%LOCALAPPDATA%\NordVPN
      （应用缓存、账号与设置状态）、
      %LOCALAPPDATA%\ProtonVPN（应用日志、会话与
      设置）与 %LOCALAPPDATA%\ExpressVPN（应用
      日志、账号与设置状态）本身三面零覆盖——
      卸载递归删连带删 VPN 账号、会话与设置
      状态，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Mullvad VPN') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\NordVPN') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\ProtonVPN') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\ExpressVPN') or
    { 云同步客户端数据根精确同拒（第二百零七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Dropbox（info.json 账号/host
      与同步实例状态）、%LOCALAPPDATA%\Google\DriveFS
      （账号缓存、离线文件与 lost_and_found）、
      %LOCALAPPDATA%\Box\Box（data 同步库、cache
      离线缓存与 logs）与
      %LOCALAPPDATA%\Mega Limited\MEGAsync（同步
      状态库与加密配置）本身三面零覆盖——卸载
      递归删连带删同步账号、实例与离线文件
      状态，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Dropbox') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Google\DriveFS') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Box\Box') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Mega Limited\MEGAsync') or
    { 备份客户端数据根精确同拒（第二百零八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %ProgramData%\Backblaze（bzdata 设置、文件
      清单与恢复状态）、%ProgramData%\Acronis
      （各服务日志、镜像与 InstallationCache）、
      %ProgramData%\Veeam（Endpoint 作业配置、
      日志与 CBT 状态）与 %ProgramData%\CrashPlan
      （.identity 身份文件、cache 文件/版本清单
      与日志）本身三面零覆盖——卸载递归删连带
      删备份作业、身份、目录清单与恢复状态，
      再无恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Backblaze') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Acronis') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Veeam') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\CrashPlan') or
    { 端点安全客户端数据根精确同拒（第二百零九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %ProgramData%\Malwarebytes（MBAMService 与
      MBAMInstallerService 全局应用数据）、
      %ProgramData%\Kaspersky Lab（trace/dump、
      报告与 QB 隔离备份）、%ProgramData%\Sophos
      （Endpoint Defense 取证快照与 AutoUpdate
      仓库）与 %ProgramData%\AVAST Software
      （Avast 扫描报告与日志）本身三面零覆盖——
      卸载递归删连带删防护状态、隔离、报告与
      更新数据，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Malwarebytes') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Kaspersky Lab') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Sophos') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\AVAST Software') or
    { 游戏存档与世界数据根精确同拒（第二百一十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\.minecraft（Minecraft 世界存档、
      资源包与截图）、%APPDATA%\Factorio（存档、
      模组与配置）、%APPDATA%\StardewValley
      （农场存档）与 %APPDATA%\Ryujinx（模拟器
      存档、固件密钥与配置）本身三面零覆盖——
      卸载递归删连带删世界、存档与模组，再无
      恢复。精确相等即危险；专用子目录照常
      放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\.minecraft') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Factorio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\StardewValley') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Ryujinx') or
    { 财务记账客户端数据根精确同拒（第二百一十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\GnuCash（用户数据、已存报表与
      配置）、%APPDATA%\Quicken（应用数据）、
      %ProgramData%\Intuit（QuickBooks 版本与
      公司文件目录）与 %ProgramData%\Sage
      （Sage 50 Accounts 数据）本身三面零覆盖——
      卸载递归删连带删账本、公司文件与记账
      状态，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GnuCash') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Quicken') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Intuit') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Sage') or
    { 图片查看与管理工具数据根精确同拒（第二百一十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\IrfanView（i_view32.ini 设置与
      最近文件）、%APPDATA%\XnViewMP（xnview.ini
      设置、快捷键与目录数据库）、
      %APPDATA%\FastStone（FSIV 设置与历史
      数据库）与 %APPDATA%\digikam（内部配置
      与下载模型）本身三面零覆盖——卸载递归删
      连带删查看器设置、目录与历史数据库，
      再无恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\IrfanView') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\XnViewMP') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\FastStone') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\digikam') or
    { 虚拟化与模拟器数据根精确同拒（第二百一十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %USERPROFILE%\.VirtualBox（VirtualBox.xml
      全局设置与已注册虚拟机清单）、
      %APPDATA%\VMware（preferences.ini 偏好与
      清单）、%ProgramData%\BlueStacks_nxt
      （Engine 实例 Data.vhdx 与
      bluestacks.conf）与
      %LOCALAPPDATA%\Genymobile（Genymotion
      用户目录虚拟设备与日志）本身三面零覆盖——
      卸载递归删连带删虚拟机与模拟器注册、偏好
      与实例磁盘，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.VirtualBox') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\VMware') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\BlueStacks_nxt') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Genymobile') or
    { 截图工具数据根精确同拒（第二百一十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\ShareX（ApplicationConfig 与
      HotkeysConfig 设置与截图历史）、
      %APPDATA%\flameshot（flameshot.ini 配置）、
      %LOCALAPPDATA%\TechSmith（Snagit 用户设置
      与 DataStore 自动保存捕获）与
      %APPDATA%\PicPick（picpick.ini 设置）本身
      三面零覆盖——卸载递归删连带删截图设置、历史
      与自动保存捕获，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\ShareX') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\flameshot') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\TechSmith') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PicPick') or
    { PDF 阅读与编辑工具数据根精确同拒（第二百一十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Foxit Software（Foxit PDF
      Reader/Editor 预定义文本与设置）、
      %APPDATA%\PDF-XChange（用户数据、印章与
      脚本）、%APPDATA%\Nitro（Nitro PDF
      Creator 数据）与 %LOCALAPPDATA%\PDF24
      （Toolbox WebView2 用户数据与崩溃转储）本身
      三面零覆盖——卸载递归删连带删 PDF 工具设置、
      印章、脚本与 Toolbox 数据，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Foxit Software') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PDF-XChange') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Nitro') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\PDF24') or
    { 游戏启动器数据根精确同拒（第二百一十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\EpicGamesLauncher（Epic Games
      Launcher 的 Saved 配置、日志与 webcache）、
      %LOCALAPPDATA%\Battle.net（Battle.net 应用
      本地数据与缓存）、%LOCALAPPDATA%\Ubisoft
      Game Launcher（Ubisoft Connect 缓存、设置与
      日志）与 %LOCALAPPDATA%\GOG.com（GOG Galaxy
      的 storage、设置、数据库与 webcache）本身
      三面零覆盖——卸载递归删连带删启动器设置、库
      状态与本地数据，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\EpicGamesLauncher') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Battle.net') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Ubisoft Game Launcher') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\GOG.com') or
    { 科教创作工具数据根精确同拒（第二百一十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\OpenSCAD（用户配置与模板、
      配色）、%LOCALAPPDATA%\MuseScore（MuseScore4
      工作区、扩展与本地乐谱副本）、
      %APPDATA%\Stellarium（config.ini 与用户数据、
      脚本）与 %APPDATA%\GeoGebra（Classic 6
      设置）本身三面零覆盖——卸载递归删连带删工具
      设置、工作区与用户数据，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\OpenSCAD') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\MuseScore') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Stellarium') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GeoGebra') or
    { 视频剪辑工具数据根精确同拒（第二百一十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\kdenlive（素材库与特效模板）、
      %APPDATA%\LosslessCut（设置、快捷键、日志与
      缓存）、%LOCALAPPDATA%\CapCut（User Data 草稿
      项目与缓存）与 %LOCALAPPDATA%\Meltytech
      （Shotcut 日志、缓存与预设）本身三面零覆盖——
      卸载递归删连带删编辑器设置、素材库、预设与
      草稿项目，再无恢复。精确相等即危险；专用子
      目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\kdenlive') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\LosslessCut') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\CapCut') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Meltytech') or
    { RAW 照片编辑工具数据根精确同拒（第二百一十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\darktable（配置与图库数据库）、
      %LOCALAPPDATA%\RawTherapee（设置与自定义处理
      配置文件）、%LOCALAPPDATA%\CaptureOne（预设、
      工作区与目录备份）与 %LOCALAPPDATA%\DxO
      （PhotoLab 预设、光学模块与用户配置）本身三面
      零覆盖——卸载递归删连带删编辑器配置、图库
      数据库、预设与备份，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\darktable') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\RawTherapee') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\CaptureOne') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\DxO') or
    { 思维导图与图表工具数据根精确同拒（第二百二十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\draw.io（桌面版用户数据：config.json、
      编辑器配置与设置、Local Storage、插件与备份）、
      %APPDATA%\Freeplane（按版本用户目录：
      auto.properties 设置与快捷键、脚本与日志）、
      %APPDATA%\yWorks\yEd（settings.xml、
      realizers.xml 与用户调色板）与
      %LOCALAPPDATA%\TheBrain（MetaDB 元数据库、偏好
      与日志）本身三面零覆盖——卸载递归删连带删图表与
      思维导图工具设置、脚本、调色板与元数据库，再无
      恢复。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\draw.io') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Freeplane') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\yWorks\yEd') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\TheBrain') or
    { 翻译工具数据根精确同拒（第二百二十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\OmegaT（配置目录：omegat.prefs 偏好、
      filters.xml、脚本与插件）、%APPDATA%\MemoQ
      （偏好、停靠布局、忽略列表与 Log 日志）、
      %APPDATA%\Trados（Trados Studio 用户设置、用户
      配置文件与插件）与 %APPDATA%\Virtaal（设置、
      tm.db 翻译记忆库与未保存恢复副本）本身三面零
      覆盖——卸载递归删连带删翻译工具设置、翻译记忆、
      配置文件与插件，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\OmegaT') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\MemoQ') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Trados') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Virtaal') or
    { 家谱工具数据根精确同拒（第二百二十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\RootsMagic（RootsMagicUser.xml 程序
      设置、文件夹设置与最近列表）、%APPDATA%\Calico Pie
      （Family Historian 设置）、%APPDATA%\Incline
      Software（Ancestral Quest ancquest.ini 设置）与
      %LOCALAPPDATA%\gramps（Gramps 用户目录：
      gramps.ini 偏好、grampsdb 家谱数据库与插件）本身
      三面零覆盖——卸载递归删连带删家谱工具设置、数据
      库与插件，再无恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\RootsMagic') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Calico Pie') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Incline Software') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\gramps') or
    { 文献管理工具数据根精确同拒（第二百二十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\EndNote（EndNote 偏好、Searches 保存
      检索与 Logs）、%APPDATA%\Swiss Academic
      Software（Citavi StartupSettings 用户数据目录
      指针）、%LOCALAPPDATA%\Mendeley Ltd（Mendeley
      Desktop 文库数据库与 Downloaded PDF）与
      %LOCALAPPDATA%\org.jabref（JabRef 备份、Lucene
      全文索引与 ssl 存储）本身三面零覆盖——卸载递归
      删连带删文献管理工具设置、文库与备份，再无
      恢复。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\EndNote') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Swiss Academic Software') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Mendeley Ltd') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\org.jabref') or
    { 任务项目管理工具数据根精确同拒（第二百二十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Todoist（Todoist 桌面应用数据与
      离线缓存）、%APPDATA%\Asana（Asana 桌面
      配置文件与缓存）、%APPDATA%\ClickUp（ClickUp
      桌面 Preferences、剪贴板历史与缓存）与
      %APPDATA%\Linear（Linear 桌面 Cache、Code
      Cache 与 GPUCache）本身三面零覆盖——卸载递归
      删连带删任务项目管理工具设置、离线数据与
      缓存，再无恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Todoist') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Asana') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ClickUp') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Linear') or
    { 音乐流媒体客户端数据根精确同拒（第二百二十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\TIDAL（TIDAL 桌面设置与 Cache）、
      %APPDATA%\deezer-desktop（Deezer 桌面离线
      下载 Cache）、%LOCALAPPDATA%\Qobuz（Qobuz
      桌面程序与数据）与 %LOCALAPPDATA%\Amazon
      Music（Amazon Music 本地 Data 缓存）本身三面
      零覆盖——卸载递归删连带删音乐流媒体客户端
      设置、离线数据与缓存，再无恢复。精确相等即
      危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\TIDAL') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\deezer-desktop') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Qobuz') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Amazon Music') or
    { 字幕编辑与转写工具数据根精确同拒（第二百二十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Subtitle Edit（Subtitle Edit
      安装版数据文件夹、设置与下载组件）、
      %APPDATA%\Aegisub（Aegisub 用户配置、自动
      备份与 automation 脚本）、%APPDATA%\Gaupol
      （Gaupol Windows 配置档目录）与
      %LOCALAPPDATA%\Buzz（Buzz 转写模型缓存）
      本身三面零覆盖——卸载递归删连带删字幕编辑
      与转写工具设置、备份、脚本与模型缓存，再无
      恢复。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Subtitle Edit') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Aegisub') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Gaupol') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Buzz') or
    { 音乐库管理与标签工具数据根精确同拒（第二百二十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\MusicBee（MusicBee 设置、库偏好
      与插件）、%APPDATA%\Mp3tag（Mp3tag 标准
      安装配置文件夹）、%APPDATA%\MusicBrainz
      （Picard.ini 设置）与
      %LOCALAPPDATA%\Strawberry（Strawberry
      收藏封面与库数据）本身三面零覆盖——卸载递归
      删连带删音乐库管理与标签工具设置、库数据、
      插件与封面，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\MusicBee') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Mp3tag') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\MusicBrainz') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Strawberry') or
    { RSS订阅阅读器数据根精确同拒（第二百二十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Fluent Reader（Fluent Reader
      订阅与阅读状态）、%LOCALAPPDATA%\RSS Guard 5
      （RSS Guard 用户数据、配置与数据库）、
      %LOCALAPPDATA%\QuiteRss（QuiteRSS feeds.db
      订阅数据库）与 %LOCALAPPDATA%\FeedDemon
      （FeedDemon 订阅与 Watches 数据）本身三面
      零覆盖——卸载递归删连带删 RSS 订阅阅读器
      订阅、阅读状态、配置与数据库，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Fluent Reader') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\RSS Guard 5') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\QuiteRss') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\FeedDemon') or
    { 终端模拟器数据根精确同拒（第二百二十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\alacritty（Alacritty alacritty.toml
      配置）、%APPDATA%\Tabby（Tabby config.yaml
      配置档与设置）、%APPDATA%\Hyper（Hyper
      .hyper.js 配置与插件）与 %APPDATA%\electerm
      （electerm 已存连接、设置与数据库）本身三面
      零覆盖——卸载递归删连带删终端模拟器配置、
      配置档、插件、已存连接与数据库，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\alacritty') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Tabby') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Hyper') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\electerm') or
    { DJ软件数据根精确同拒（第二百三十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\VirtualDJ（VirtualDJ
      database.xml 数据库、设置、播放列表与历史）、
      %LOCALAPPDATA%\Serato（Serato 曲库数据库、
      历史与偏好）、%LOCALAPPDATA%\Native
      Instruments\Traktor（Traktor 流媒体与分析
      数据）与 %APPDATA%\Pioneer\rekordbox6
      （rekordbox 曲库数据库、cue 点与播放列表）
      本身三面零覆盖——卸载递归删连带删 DJ 曲库
      数据库、播放列表、cue 点、历史与设置，
      再无恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\VirtualDJ') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Serato') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Native Instruments\Traktor') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Pioneer\rekordbox6') or
    { 外设配置软件数据根精确同拒（第二百三十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\LGHUB（Logitech G HUB
      settings.db 设备配置与设置）、
      %LOCALAPPDATA%\Razer（Razer Synapse 本地
      设备数据）、%APPDATA%\Corsair（CORSAIR
      iCUE 配置文件与 CUE Backup）与
      %APPDATA%\Elgato\StreamDeck（Stream Deck
      配置文件与配置备份）本身三面零覆盖——
      卸载递归删连带删外设配置、宏、灯效与
      设置，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\LGHUB') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Razer') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Corsair') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Elgato\StreamDeck') or
    { 字体管理工具数据根精确同拒（第二百三十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\FontBase（FontBase 收藏、标签
      与设置）、%LOCALAPPDATA%\Extensis\
      Connect Fonts（Connect Fonts 字体库）、
      %LOCALAPPDATA%\Extensis\Suitcase Fusion
      （Suitcase Fusion 字体库）与 %APPDATA%\
      Proxima Software\FontExpert（FontExpert
      已知字体数据库与库数据）本身三面零覆盖——
      卸载递归删连带删字体收藏、字体库、标签与
      设置，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\FontBase') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Extensis\Connect Fonts') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Extensis\Suitcase Fusion') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Proxima Software\FontExpert') or
    { 家庭媒体服务器数据根精确同拒（第二百三十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Plex Media Server（Plex
      媒体库数据库、元数据与设置）、%APPDATA%\
      Emby-Server（Emby Server 配置、用户、数据库、
      插件与元数据）、%ProgramData%\Jellyfin\Server
      （Jellyfin 媒体库数据库、配置与日志）与
      %ProgramData%\UMS（Universal Media Server
      配置档与媒体数据库）本身三面零覆盖——卸载
      递归删连带删媒体库数据库、元数据、用户与
      服务器设置，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Plex Media Server') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Emby-Server') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Jellyfin\Server') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\UMS') or
    { 业余无线电工具数据根精确同拒（第二百三十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\WSJT-X（WSJT-X 日志与可写
      文件）、%USERPROFILE%\fldigi.files（fldigi
      配置、宏与日志）、%APPDATA%\Log4OM2
      （Log4OM 配置与数据结构）与 %APPDATA%\
      GridTracker2（GridTracker2 设置、备份日志与
      呼号数据库）本身三面零覆盖——卸载递归删连带
      删电台日志、配置、宏与设置，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\WSJT-X') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\fldigi.files') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Log4OM2') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GridTracker2') or
    { 天文摄影工具数据根精确同拒（第二百三十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\NINA（N.I.N.A. 配置档、插件
      与日志）、%LOCALAPPDATA%\siril（Siril 配置与
      标注星表）、%APPDATA%\SharpCap（拍摄配置档
      与传感器分析数据）与 %LOCALAPPDATA%\PHD2
      （暗场库、坏点图与日志）本身三面零覆盖——
      卸载递归删连带删配置档、配置、星表与校准
      数据，再无恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\NINA') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\siril') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SharpCap') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\PHD2') or
    { 标签打印工具数据根精确同拒（第二百三十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\DYMO（DYMO Connect 设置与
      重置文件夹）、%PROGRAMDATA%\NiceLabel
      （NiceLabel 系统文件夹与 product.config）、
      %PROGRAMDATA%\Zebra Technologies
      （ZebraDesigner 3 系统数据）与
      %PROGRAMDATA%\Brady Corp（Brady Workstation
      AddinsData、日志与 GHS 数据库）本身三面零
      覆盖——卸载递归删连带删设置、系统配置、
      插件数据与数据库，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\DYMO') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\NiceLabel') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Zebra Technologies') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Brady Corp') or
    { 激光雕刻与CNC加工工具数据根精确同拒（第二百三十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\LightBurn（LightBurn 偏好与
      设备配置档）、%APPDATA%\xTool Creative Space
      （XCS 缓存与 Local Storage）、
      %PROGRAMDATA%\Vectric（VCarve 应用数据、刀具
      数据库与后处理器）与 %APPDATA%\gSender
      （gSender 配置与日志）本身三面零覆盖——卸载
      递归删连带删偏好、设备配置档、刀具数据库、
      后处理器与机器配置，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\LightBurn') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\xTool Creative Space') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Vectric') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\gSender') or
    { 无人机地面站与飞控配置工具数据根精确同拒（第二百三十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\org.qgroundcontrol（QGroundControl.ini
      设置）、%PROGRAMDATA%\Mission Planner（跨用户
      地图/高程缓存与参数缓存）、
      %LOCALAPPDATA%\betaflight-configurator（NW.js
      User Data 配置）与 %APPDATA%\DJI Assistant 2
      （升级日志）本身三面零覆盖——卸载递归删连带删
      地面站设置、缓存与日志，再无恢复。精确相等即
      危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\org.qgroundcontrol') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Mission Planner') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\betaflight-configurator') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\DJI Assistant 2') or
    { 骑行训练与运动数据分析工具数据根精确同拒（第二百三十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Zwift（Activities/Logs/Workouts）、
      %APPDATA%\TrainerRoad（本地应用数据）、
      %APPDATA%\goldencheetah.org（GoldenCheetah.ini
      系统设置）与 %LOCALAPPDATA%\MyWhoosh（活动 FIT
      缓存）本身三面零覆盖——卸载递归删连带删训练
      活动、训练课、设置与缓存，再无恢复。精确相等即
      危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Zwift') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\TrainerRoad') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\goldencheetah.org') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\MyWhoosh') or
    { 航空飞行计划与飞行模拟辅助工具数据根精确同拒（第二百四十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\ABarthel（Little Navmap 设置/数据库/
      日志簿）、%APPDATA%\Navigraph Charts（window-
      state.json/logs）、%APPDATA%\Orbx\Volanta（logs/
      plugins）与 %APPDATA%\HiFi（Active Sky AS_FS
      数据）本身三面零覆盖——卸载递归删连带删飞行
      计划、日志簿、设置、插件与天气数据，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ABarthel') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Navigraph Charts') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Orbx\Volanta') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\HiFi') or
    { 棋类对弈与分析工具数据根精确同拒（第二百四十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\ChessBase（Engines.UCI 引擎设置）、
      %APPDATA%\Sabaki（围棋 SGF 编辑器设置/引擎/日志）、
      %APPDATA%\Ogatak（围棋 GUI 数据）与
      %APPDATA%\HIARCS Chess（开局书/学习文件/自动保存
      棋局）本身三面零覆盖——卸载递归删连带删引擎
      设置、棋谱、分析数据与开局书，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ChessBase') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Sabaki') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Ogatak') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\HIARCS Chess') or
    { 虚拟桌面跑团与地图制作工具数据根精确同拒（第二百四十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\SmiteWorks\Fantasy Grounds（战役/角色/
      扩展/模块/规则集/棋子）、
      %LOCALAPPDATA%\FoundryVTT（世界/模块/系统/配置）、
      %APPDATA%\Dungeondraft（配置/素材包）与
      %APPDATA%\Wonderdraft（素材包/笔刷/主题）本身
      三面零覆盖——卸载递归删连带删战役、世界、地图
      素材与设置，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SmiteWorks\Fantasy Grounds') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\FoundryVTT') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Dungeondraft') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Wonderdraft') or
    { 游戏模组管理器工具数据根精确同拒（第二百四十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Vortex（模组档案/暂存/下载/配置）、
      %APPDATA%\r2modmanPlus-local（各游戏 profiles/
      缓存/配置）、%APPDATA%\Thunderstore Mod Manager
      （DataFolder 各游戏 profiles/缓存）与
      %APPDATA%\CurseForge（agent/logs/设置缓存）本身
      三面零覆盖——卸载递归删连带删模组档案、
      profiles、缓存与设置，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Vortex') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\r2modmanPlus-local') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Thunderstore Mod Manager') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\CurseForge') or
    { 漫画阅读与管理工具数据根精确同拒（第二百四十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\YACReader（书库设置/阅读数据）、
      %APPDATA%\cYo\ComicRack（书库数据库/脚本/设置）、
      %APPDATA%\cYo\ComicRack Community Edition
      （书库数据库/脚本/设置）与 %APPDATA%\OpenComic
      （书库/书签/设置）本身三面零覆盖——卸载递归删
      连带删书库数据、脚本、书签与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\YACReader') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\cYo\ComicRack') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\cYo\ComicRack Community Edition') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\OpenComic') or
    { 电子书阅读与编辑工具数据根精确同拒（第二百四十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\sigil-ebook\sigil（偏好/词典/模板/
      工作区）、%APPDATA%\EDRLab.ThoriumReader（导入
      出版物/书库数据库/书签/批注）、
      %APPDATA%\koodo-reader（书库图书/封面/配置数据库/
      笔记/进度）与 %LOCALAPPDATA%\Kobo\Kobo Desktop
      Edition（同步 kepub 图书/Kobo.sqlite）本身三面
      零覆盖——卸载递归删连带删偏好、出版物、书库
      数据、笔记与设置，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\sigil-ebook\sigil') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\EDRLab.ThoriumReader') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\koodo-reader') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Kobo\Kobo Desktop Edition') or
    { 食谱管理软件数据根精确同拒（第二百四十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Paprika Recipe Manager 3（食谱
      数据库/照片/餐单/购物清单）、
      %LOCALAPPDATA%\DVO\Cook'n（食谱数据库工作区/
      食谱集/设置）、%LOCALAPPDATA%\Radium Technologies\
      Living Cookbook（食谱数据库/食材/设置）与
      %ProgramData%\MasterCook 20（MC World 数据/
      食谱集/收藏状态）本身三面零覆盖——卸载递归删
      连带删食谱、数据库、餐单与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Paprika Recipe Manager 3') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\DVO\Cook''n') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Radium Technologies\Living Cookbook') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\MasterCook 20') or
    { 刺绣制版软件数据根精确同拒（第二百四十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %ProgramData%\Wilcom\Hatch Embroidery（自定义
      字体/资产/版本状态）、%ProgramData%\Wilcom\
      EmbroideryStudio（设计模板/自定义资产）、
      %ProgramData%\BERNINA\BERNINA Embroidery（边框/
      字体/纹样/印章/模板/默认设置）与
      %APPDATA%\EMBIRD64（用户数据/插件/设置）本身
      三面零覆盖——卸载递归删连带删刺绣资产、模板、
      字体与设置，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Wilcom\Hatch Embroidery') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Wilcom\EmbroideryStudio') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\BERNINA\BERNINA Embroidery') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\EMBIRD64') or
    { 家装设计软件数据根精确同拒（第二百四十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\eTeks\Sweet Home 3D（偏好/导入
      家具/纹理/插件/恢复）、%APPDATA%\Chief
      Architect Inc（程序偏好）、%APPDATA%\IMSI
      Design（FloorPlan 用户数据/设置）与
      %ProgramData%\IMSI Design（共享 FloorPlan
      数据）本身三面零覆盖——卸载递归删连带删家装
      资产、库、模板与设置，再无恢复。精确相等即
      危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\eTeks\Sweet Home 3D') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Chief Architect Inc') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\IMSI Design') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\IMSI Design') or
    { 刻字裁切机软件数据根精确同拒（第二百四十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\com.aspexsoftware.Silhouette_Studio
      （偏好/自定义材料设置）、%ProgramData%\
      com.aspexsoftware.Silhouette_Studio.8（本地
      设计库）、%APPDATA%\SignCut（Pro 1 裁切机
      设置）与 %APPDATA%\SignCut 2（Pro 2 裁切机
      设置）本身三面零覆盖——卸载递归删连带删设计
      库、自定义材料、偏好与裁切机设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\com.aspexsoftware.Silhouette_Studio') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\com.aspexsoftware.Silhouette_Studio.8') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SignCut') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SignCut 2') or
    { 积木建模软件数据根精确同拒（第二百五十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Stud.io（自定义零件/装饰/
      调色板）、%LOCALAPPDATA%\Stud.io Backup
      （自定义零件与调色板备份）、%APPDATA%\LDCad
      （配置/零件箱/脚本）与 %LOCALAPPDATA%\
      LPub3D Software\LPub3D（配置/零件库/渲染
      设置）本身三面零覆盖——卸载递归删连带删自
      定义零件、装饰、调色板、配置、脚本、零件库
      与渲染设置，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Stud.io') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Stud.io Backup') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\LDCad') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\LPub3D Software\LPub3D') or
    { 剧本与长篇写作软件数据根精确同拒（第二百五十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Final Draft（数据/语言文件/剧本
      备份）、%APPDATA%\Fade In（词典/模板/自动
      保存备份/快捷键映射）、%LOCALAPPDATA%\
      LiteratureAndLatte\Scrivener（项目模板/布局/
      编译设置/剧本格式/个人词表/主题/自动备份）与
      %LOCALAPPDATA%\Movie Magic Screenwriter
      （设置）本身三面零覆盖——卸载递归删连带删剧本
      备份、模板、布局、编译与剧本格式设置、词典、
      词表、主题与设置，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Final Draft') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Fade In') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\LiteratureAndLatte\Scrivener') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Movie Magic Screenwriter') or
    { 直播制作软件数据根精确同拒（第二百五十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\slobs-client（Streamlabs Desktop
      用户数据/场景集合/设置/缓存）、%ProgramData%\
      XSplit\Broadcaster（演示文稿备份/崩溃转储）、
      %APPDATA%\Wirecast（偏好设置）与
      %APPDATA%\ManyCam（设置/日志）本身三面零
      覆盖——卸载递归删连带删场景集合、演示文稿备份、
      偏好设置、设置、日志与缓存，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\slobs-client') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\XSplit\Broadcaster') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Wirecast') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ManyCam') or
    { 屏幕录制软件数据根精确同拒（第二百五十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\TechSmith\Camtasia（Camtasia
      授权与应用数据）、%APPDATA%\Loom（日志/设置）、
      %APPDATA%\Blueberry（FlashBack 录制设置）与
      %LOCALAPPDATA%\Movavi\Screen Recorder（缓存/
      应用数据）本身三面零覆盖——卸载递归删连带删授权
      与应用数据、日志、设置与缓存，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\TechSmith\Camtasia') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Loom') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Blueberry') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Movavi\Screen Recorder') or
    { 词典翻译软件数据根精确同拒（第二百五十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\GoldenDict（GoldenDict 配置与索引）、
      %APPDATA%\DeepL Voice（设置、会议转写与日志）、
      %LOCALAPPDATA%\Yodao\DeskDict（有道词典设置、
      生词本与离线词库）与 %LOCALAPPDATA%\
      Francochinois\eudic（欧路词典本地词典、学习
      数据与缓存）本身三面零覆盖——卸载递归删连带删
      配置、转写、生词本、词库与学习数据，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GoldenDict') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\DeepL Voice') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Yodao\DeskDict') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Francochinois\eudic') or
    { 统计分析软件数据根精确同拒（第二百五十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\RStudio（RStudio 内部状态、打开
      文档、未保存源文件与日志）、%APPDATA%\IBM\
      SPSS Statistics（SPSS Statistics 用户偏好与已装
      扩展）、%LOCALAPPDATA%\OriginLab（Origin 已装
      应用、模板与定制数据）与 %APPDATA%\
      GraphPad Software\Prism（Prism 偏好、配色方案、
      自定义方程与日志）本身三面零覆盖——卸载递归删
      连带删状态、未保存源文件、偏好、扩展、应用、
      模板、方程与日志，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\RStudio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\IBM\SPSS Statistics') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\OriginLab') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GraphPad Software\Prism') or
    { 模拟赛车伴随工具数据根精确同拒（第二百五十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\SimHubWpf（SimHub 设置、许可证
      激活与启动偏好）、%LOCALAPPDATA%\Britton_IT_Ltd
      （CrewChief 配置文件与全部设置）、
      %LOCALAPPDATA%\Racelabapps（RaceLab 本地安装
      与设置数据）与 %APPDATA%\Kapps（Kapps 设置，
      官方 FAQ 指明备份此夹）本身三面零覆盖——卸载
      递归删连带删设置、许可证激活、配置、布局与
      叠加层偏好，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\SimHubWpf') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Britton_IT_Ltd') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Racelabapps') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Kapps') or
    { 软件定义无线电接收与解码工具数据根精确同拒（第二百五十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\SDR-RADIO.com (V3)（SDR Console 收藏、
      滤波器定义与卫星 TLE 缓存）、%APPDATA%\f4exb\
      SDRangel（SDRangel 配置与航空数据库等下载数据）、
      %APPDATA%\SDRplay（SDRuno 设置 ini 与日志）与
      %APPDATA%\UniTrunker（UniTrunker.xml 电台系统
      数据与 Configure.xml 接收机配置）本身三面
      零覆盖——卸载递归删连带删收藏、滤波器定义、配置、
      设置与电台系统数据，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SDR-RADIO.com (V3)') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\f4exb\SDRangel') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SDRplay') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\UniTrunker') or
    { 像素画与精灵图编辑工具数据根精确同拒（第二百五十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Aseprite（aseprite.ini 偏好、自定义
      画笔、快捷键与 sessions 恢复备份）、
      %LOCALAPPDATA%\Piskel（User Data 本地数据与
      缓存）、%APPDATA%\PyxelEdit（local store
      settings 快捷键与日志）与 %APPDATA%\
      Pixelorama（config.ini 设置、logs 与 layouts）
      本身三面零覆盖——卸载递归删连带删偏好、画笔、
      快捷键、恢复备份、设置与布局，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Aseprite') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Piskel') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PyxelEdit') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Pixelorama') or
    { 扫描与OCR工具数据根精确同拒（第二百五十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\ABBYY（FineReader 设置与用户
      词典）、%APPDATA%\NAPS2（profiles.xml/
      config.xml 扫描配置档与 OCR 组件）、
      %APPDATA%\LaserSoft Imaging（SilverFast
      偏好与 NegaFix 配置档）与 %APPDATA%\
      ScanSoft\OmniPage18（OmniPage 分区/增强
      模板、训练文件、用户词典与工作流）本身
      三面零覆盖——卸载递归删连带删设置、配置档、
      模板、词典与工作流，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ABBYY') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\NAPS2') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\LaserSoft Imaging') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ScanSoft\OmniPage18') or
    { 桌面壁纸与桌面小部件工具数据根精确同拒（第二百六十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Rainmeter（Rainmeter.ini 设置、
      布局与插件）、%LOCALAPPDATA%\Lively
      Wallpaper（壁纸与设置）、%LOCALAPPDATA%\
      DisplayFusion（壁纸历史、日志与生成壁纸
      文件）与 %APPDATA%\Stardock\Fences（布局
      快照、备份与排障日志）本身三面零覆盖——卸载
      递归删连带删设置、布局、壁纸、历史、快照与
      备份，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Rainmeter') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Lively Wallpaper') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\DisplayFusion') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Stardock\Fences') or
    { BIM建筑信息模型工具数据根精确同拒（第二百六十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Autodesk\Revit（各版本 Revit.ini、
      快捷键与插件）、%APPDATA%\Graphisoft
      （Archicad 偏好、工作环境与 Teamwork 缓存）、
      %APPDATA%\Nemetschek\Vectorworks（各版本库、
      插件、设置与工作区）与 %LOCALAPPDATA%\
      Trimble\Tekla Structures（各版本 user.ini、
      选项与功能区定制）本身三面零覆盖——卸载
      递归删连带删设置、快捷键、插件、偏好、工作
      环境、库、工作区与定制，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Autodesk\Revit') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Graphisoft') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Nemetschek\Vectorworks') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Trimble\Tekla Structures') or
    { UI原型设计工具数据根精确同拒（第二百六十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Figma（桌面版 Desktop/
      DesktopProfile 缓存与会话）、
      %LOCALAPPDATA%\Axure（本地设置与各版本
      自动保存项目备份）、%APPDATA%\Balsamiq\
      Balsamiq Wireframes（Support Folder 项目
      备份 LocalFiles/UnsavedFiles）与
      %LOCALAPPDATA%\Justinmind（Default 日志
      与工作区配置）本身三面零覆盖——卸载
      递归删连带删缓存、会话、设置、自动保存
      备份、项目备份与工作区配置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Figma') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Axure') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Balsamiq\Balsamiq Wireframes') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Justinmind') or
    { 服装制版与3D试衣工具数据根精确同拒（第二百六十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\CLO（CLO/Marvelous
      Designer 应用数据）、%LOCALAPPDATA%\
      Browzwear\VStitcher（VStitcher 插件
      与日志）、%APPDATA%\Seamly2DTeam
      （Seamly2D 设置 ini）与 %LOCALAPPDATA%\
      Seamly2D（Seamly2D 运行日志）本身
      三面零覆盖——卸载递归删连带删应用数据、
      插件、日志与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\CLO') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Browzwear\VStitcher') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Seamly2DTeam') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Seamly2D') or
    { 航海导航软件数据根精确同拒（第二百六十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %ProgramData%\opencpn（OpenCPN 配置、
      航点/航线/航迹与日志）、%LOCALAPPDATA%\
      Rose Point Navigation Systems（Coastal
      Explorer 数据文件夹）、%ProgramData%\
      TimeZero（TimeZero 偏好与记录数据）与
      %ProgramData%\Expedition（Expedition
      日志/归档/配置与 marks 数据库）本身
      三面零覆盖——卸载递归删连带删配置、航点、
      航线、航迹、偏好、日志与数据库，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\\opencpn') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Rose Point Navigation Systems') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\\TimeZero') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\\Expedition') or
    { 语言学田野调查工具数据根精确同拒（第二百六十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Praat（Praat 偏好、按钮文件与
      插件）、%ProgramData%\SIL\FieldWorks（FLEx
      项目文件夹与 Linked Files）、
      %LOCALAPPDATA%\SayMore（SayMore.settings
      设置）与 %LOCALAPPDATA%\SIL\Bloom（Bloom
      ReaderTools 设置、Collections 与
      localizations）本身三面零覆盖——卸载递归
      删连带删偏好、项目、设置与收藏集，再无
      恢复。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Praat') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\\SIL\FieldWorks') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\SayMore') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\SIL\Bloom') or
    { 圣经研读工具数据根精确同拒（第二百六十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Logos（Logos 程序、Data
      资源库与索引）、%LOCALAPPDATA%\Verbum
      （Verbum 程序、Data 资源库与索引）、
      %LOCALAPPDATA%\Accordance（Accordance
      Preferences 偏好与设置）与 %APPDATA%\The Word
      （theWord 用户模块与 config 配置）本身三面
      零覆盖——卸载递归删连带删资源库、偏好与
      用户模块，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Logos') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Verbum') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Accordance') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\The Word') or
    { 2D动画与漫画绘画工具数据根精确同拒（第二百六十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Toon Boom Animation（Harmony
      偏好与设置）、%APPDATA%\CELSYSUserData
      （Clip Studio Paint 用户数据、素材与设置）、
      %APPDATA%\Pencil2D（预设与笔刷）与
      %LOCALAPPDATA%\FireAlpaca（配置、笔刷与
      预设）本身三面零覆盖——卸载递归删连带删
      偏好、素材、预设与笔刷，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Toon Boom Animation') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\CELSYSUserData') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Pencil2D') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\FireAlpaca') or
    { 数学与数值计算软件数据根精确同拒（第二百六十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Mathematica（Wolfram 用户基目录：
      偏好、初始化与应用包）、%APPDATA%\MathWorks
      （MATLAB 设置、布局与命令历史）、
      %APPDATA%\Scilab（SCIHOME 偏好与历史）与
      %APPDATA%\octave（GNU Octave GUI 设置与历史）
      本身三面零覆盖——卸载递归删连带删偏好、
      应用包、设置与历史，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Mathematica') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\MathWorks') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Scilab') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\octave') or
    { 乐谱制版软件数据根精确同拒（第二百六十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\MakeMusic（Finale 偏好、模板与
      配置）、%APPDATA%\Avid\Sibelius（Sibelius
      谱面样式、稿纸、播放配置与偏好）、
      %APPDATA%\tuxguitar（TuxGuitar 配置、历史、
      调弦与模板）与 %APPDATA%\Steinberg\Dorico 6
      （Dorico 用户配置）本身三面零覆盖——卸载
      递归删连带删偏好、模板、样式、配置与历史，
      再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\MakeMusic') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Avid\Sibelius') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\tuxguitar') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Steinberg\Dorico 6') or
    { 自酿与酒窖管理软件数据根精确同拒（第二百七十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\BeerSmith3（BeerSmith 配方、设备
      档案、原料与自动备份）、
      %APPDATA%\BeerTools Pro（BeerTools Pro
      Library.rsd 自定义原料、设备、库存、水质
      档案与风格）、%APPDATA%\brewtarget
      （Brewtarget database.sqlite 配方与选项）与
      %APPDATA%\winelib（WineLib 酒窖、品酒日志
      与数据库）本身三面零覆盖——卸载递归删连带
      删配方、档案、原料、库数据与酒窖记录，
      再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\BeerSmith3') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\BeerTools Pro') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\brewtarget') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\winelib') or
    { 交通仿真与行人疏散软件数据根精确同拒（第二百七十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Aimsun\Aimsun Next（Aimsun Next
      表格视图配置与日志）、
      %APPDATA%\PTV Vision\PTV Vissim 2026
      （Vissim defaults.inpx 与 defaults.layx
      默认值）、%APPDATA%\PTV Vision\PTV Visum 2023
      （Visum licenses.data 许可缓存与用户数据）与
      %APPDATA%\Pathfinder（Pathfinder.props
      用户偏好）本身三面零覆盖——卸载递归删连带删
      仿真设置、默认值、许可缓存与偏好，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Aimsun\Aimsun Next') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\PTV Vision\PTV Vissim 2026') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\PTV Vision\PTV Visum 2023') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Pathfinder') or
    { 摄影测量与实景三维重建软件数据根精确同拒（第二百七十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Agisoft\Metashape Pro
      （Metashape Pro 用户脚本与设置）、
      %LOCALAPPDATA%\pix4d（PIX4Dmapper 用户数据
      与许可状态）、%APPDATA%\DJI Terra（DJI
      Terra 重建缓存与日志）与
      %LOCALAPPDATA%\Autodesk\Autodesk ReCap
      （ReCap 用户数据、缓存与导入临时文件）本身
      三面零覆盖——卸载递归删连带删脚本、设置、
      许可状态、缓存与日志，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Agisoft\Metashape Pro') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\pix4d') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\DJI Terra') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Autodesk\Autodesk ReCap') or
    { 测绘与大地测量数据处理软件数据根精确同拒（第二百七十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Trimble\Trimble Business Center
      （TBC 配置、项目模板与 User.options）、
      %APPDATA%\Carlson Software（Carlson Survey
      支持与用户文件）、%APPDATA%\MicroSurvey\MSCAD
      （MicroSurvey CAD 工作区与系统设置）与
      %APPDATA%\Blue Marble Geographics\Geographic
      Calculator x64（单用户工作区、设置与自定义
      大地测量数据源）本身三面零覆盖——卸载递归删
      连带删配置、模板、符号库、工作区设置与自定义
      坐标系数据，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Trimble\Trimble Business Center') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Carlson Software') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\MicroSurvey\MSCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Blue Marble Geographics\Geographic Calculator x64') or
    { 显示器色彩校准与ICC特性文件软件数据根精确同拒（第二百七十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\DisplayCAL（配置、storage 与 logs）、
      %LOCALAPPDATA%\Datacolor（Spyder Common 设置）、
      %LOCALAPPDATA%\Calibrite\calibrite PROFILER
      （profiles 与 presets）与 %PROGRAMDATA%\X-Rite\
      i1Profiler（ColorSpaceRGB 工作流与测量参考）
      本身三面零覆盖——卸载递归删连带删校准设置、
      ICC 特性文件、预设与测量工作流，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\DisplayCAL') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Datacolor') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Calibrite\calibrite PROFILER') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\\X-Rite\i1Profiler') or
    { 文本扩展与片段管理软件数据根精确同拒（第二百七十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\PhraseExpress（phrases.pexdb 片段库与
      config.xml）、%APPDATA%\espanso（config 与 match
      YAML）、%APPDATA%\Beeftext（comboList.json 片段库）
      与 %PROGRAMDATA%\PhraseExpress（全用户默认
      config.xml）本身三面零覆盖——卸载递归删连带删片段
      库、触发词与扩展设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\PhraseExpress') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\espanso') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Beeftext') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\\PhraseExpress') or
    { 游戏开发引擎与编辑器软件数据根精确同拒（第二百七十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Godot（编辑器数据与设置、导出模板与
      app_userdata）、%APPDATA%\Unity（Asset Store 下载
      包）、%APPDATA%\GameMakerStudio2（用户设置与偏好）
      与 %PROGRAMDATA%\GameMakerStudio2（系统设置、运行时
      与构建工具）本身三面零覆盖——卸载递归删连带删编辑器
      设置、导出模板、下载资产包、偏好与运行时，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Godot') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Unity') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\GameMakerStudio2') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\\GameMakerStudio2') or
    { LaTeX 排版工具软件数据根精确同拒（第二百七十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\MiKTeX（用户配置与安装树）、
      %LOCALAPPDATA%\MiKTeX（用户数据树）、
      %APPDATA%\texstudio（编辑器设置、会话与补全
      数据）与 %APPDATA%\TUG\TeXworks（资源目录：
      补全、配置、词典与模板）本身三面零覆盖——卸载
      递归删连带删 TeX 配置、已装宏包、编辑器设置
      与模板，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\MiKTeX') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\MiKTeX') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\texstudio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\TUG\TeXworks') or
    { 磁盘空间分析工具软件数据根精确同拒（第二百七十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\WizTree3（WizTree 设置文件）、
      %APPDATA%\JAM Software\TreeSize（扫描历史）、
      %APPDATA%\JAM Software\TreeSize Professional
      （XML 配置文件）与
      %APPDATA%\JAM Software\TreeSize Free（设置）
      本身三面零覆盖——卸载递归删连带删分析器设置、
      扫描历史与配置文件，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\WizTree3') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\JAM Software\TreeSize') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\JAM Software\TreeSize Professional') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\JAM Software\TreeSize Free') or
    { 卡拉OK软件数据根精确同拒（第二百七十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Doblon\Siglos Karaoke Professional
      （设置痕迹）、
      %LOCALAPPDATA%\Doblon\Siglos Karaoke
      Professional（siglos.db 歌曲库）、
      %APPDATA%\Doblon\Siglos Karaoke Player
      （Visualizations 可视化插件）与
      %APPDATA%\Doblon\Karaoke Video Creator
      （Backgrounds 背景）本身三面零覆盖——
      卸载递归删连带删歌曲库、设置、插件与背景，
      再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Doblon\Siglos Karaoke Professional') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Doblon\Siglos Karaoke Professional') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Doblon\Siglos Karaoke Player') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Doblon\Karaoke Video Creator') or
    { 占星软件数据根精确同拒（第二百八十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Astrolabe\SolarFireX
      （漫游星盘档案）、
      %LOCALAPPDATA%\Astrolabe\SolarFireX
      （本地星盘档案）、
      %LOCALAPPDATA%\TimePassages
      （日志与崩溃转储）与
      %LOCALAPPDATA%\HorosaDesktop
      （桌面运行时数据）本身三面零覆盖——
      卸载递归删连带删星盘档案、设置、日志与
      运行时数据，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Astrolabe\SolarFireX') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Astrolabe\SolarFireX') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\TimePassages') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\HorosaDesktop') or
    { 天文馆星图软件数据根精确同拒（第二百八十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Simulation Curriculum\Starry Night Prefs
      （Starry Night 7 Sky Data 覆写与偏好）、
      %LOCALAPPDATA%\Simulation Curriculum\Starry Night 8 Prefs
      （Starry Night 8 Sky Data 覆写与偏好）、
      %LOCALAPPDATA%\skychart
      （Cartes du Ciel 配置与数据库）与
      %APPDATA%\Knightware\Deep-Sky Planner 9
      （应用数据与轨道根数）本身三面零覆盖——
      卸载递归删连带删 Sky Data、偏好、配置、
      数据库与观测数据，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Simulation Curriculum\Starry Night Prefs') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Simulation Curriculum\Starry Night 8 Prefs') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\skychart') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Knightware\Deep-Sky Planner 9') or
    { 声学测量与房间校正软件数据根精确同拒（第二百八十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %USERPROFILE%\REW（REW 诊断日志、测量临时
      副本与 rewprefs.txt 偏好）、Documents\Smaart Suite
      （Smaart 配置与麦克风校正曲线）、
      %LOCALAPPDATA%\Sonarworks\SoundID Reference
      （扬声器/耳机校准档案、麦克风档案与
      Systemwide 配置）与 %LOCALAPPDATA%\ARC Genesis
      （ARC Genesis 麦克风校准文件）本身三面
      零覆盖——卸载递归删连带删测量日志、配置、
      校准档案与校正数据，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\REW') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Smaart Suite') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Sonarworks\SoundID Reference') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\ARC Genesis') or
    { Git图形客户端软件数据根精确同拒（第二百八十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\.gitkraken（GitKraken Desktop
      profiles、偏好与集成状态）、
      %LOCALAPPDATA%\Atlassian\SourceTree
      （SourceTree 书签、打开标签页、托管账号、
      自定义动作与日志）、
      %APPDATA%\GitHub Desktop（GitHub Desktop
      用户数据与日志）与 %APPDATA%\syntevo\SmartGit
      （SmartGit 各主版本设置目录、许可证与日志）
      本身三面零覆盖——卸载递归删连带删
      profiles、偏好、书签、仓库列表、设置与
      日志，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\.gitkraken') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Atlassian\SourceTree') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GitHub Desktop') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\syntevo\SmartGit') or
    { 网络抓包与代理调试软件数据根精确同拒（第二百八十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Wireshark（Wireshark 个人配置：
      profiles、偏好、过滤器与插件）、
      Documents\Fiddler2（Fiddler Classic Captures
      历史、Scripts 与 Inspectors）、
      %APPDATA%\Charles（Charles charles.config）与
      %USERPROFILE%\.mitmproxy（mitmproxy
      config.yaml 与 CA 证书文件）本身三面
      零覆盖——卸载递归删连带删 profiles、抓包
      历史、脚本、配置与证书，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Wireshark') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Fiddler2') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Charles') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.mitmproxy') or
    { 电路仿真软件数据根精确同拒（第二百八十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\LTspice（LTspice 库、符号与
      示例）、%PROGRAMDATA%\National Instruments\
      Circuit Design Suite（Multisim 主元件
      数据库）、%PROGRAMDATA%\Labcenter
      Electronics\Proteus 9 Professional（Proteus
      库、示例与 MCAD 模型）与 %APPDATA%\SIMetrix
      Technologies\SIMetrix800（SIMetrix 用户器件
      目录与配置）本身三面零覆盖——卸载递归删连带
      删库、符号、元件数据库、模型与配置，再无
      恢复。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\LTspice') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\National Instruments\Circuit Design Suite') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Labcenter Electronics\Proteus 9 Professional') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SIMetrix Technologies\SIMetrix800') or
    { 化学结构与分子建模软件数据根精确同拒
      （第二百八十六批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\OpenChemistry\Avogadro
      （Avogadro 用户插件与数据）、%USERPROFILE%\
      chemaxon（MarvinSketch 配置、模板与同源
      基团定义）、%PROGRAMDATA%\
      PerkinElmerInformatics（ChemDraw Items
      偏好、模板、昵称与热键）与
      %LOCALAPPDATA%\UCSF\ChimeraX（ChimeraX
      偏好、历史与用户束）本身三面零覆盖——卸载
      递归删连带删插件、模板、偏好、昵称与束，
      再无恢复。精确相等即危险；专用子目录照常
      放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\OpenChemistry\Avogadro') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\chemaxon') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\PerkinElmerInformatics') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\UCSF\ChimeraX') or
    { 显微成像与生物图像分析软件数据根精确同拒
      （第二百八十七批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %USERPROFILE%\.imagej（ImageJ/Fiji IJ_Prefs
      偏好）、%APPDATA%\QuPath（QuPath 按版本
      扩展与用户数据）、%LOCALAPPDATA%\napari
      （napari 按环境 settings.yaml 设置）与
      %LOCALAPPDATA%\Micro-Manager
      （Micro-Manager 用户档案与采集设置）本身
      三面零覆盖——卸载递归删连带删偏好、扩展、
      设置与档案，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.imagej') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\QuPath') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\napari') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Micro-Manager') or
    { 遥感与地理空间影像处理软件数据根精确同拒
      （第二百八十八批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\SNAP（ESA SNAP Desktop 配置、
      偏好与扩展模块）、%USERPROFILE%\.idl
      （ENVI 偏好、扩展与自定义代码）、
      %LOCALAPPDATA%\GlobalMapper（Global Mapper
      自定义设置、着色器与在线源）与
      %APPDATA%\ESRI\ArcGISPro（ArcGIS Pro
      漫游收藏与设置）本身三面零覆盖——卸载
      递归删连带删配置、偏好、扩展与设置，
      再无恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SNAP') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.idl') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\GlobalMapper') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ESRI\ArcGISPro') or
    { 动作捕捉与运动分析软件数据根精确同拒
      （第二百八十九批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\Kinovea（Kinovea 偏好、插件与
      镜头标定）、%APPDATA%\Vicon（Vicon Nexus
      私有配置）、%APPDATA%\Qualisys（Qualisys
      QTM 项目预设）与
      %ProgramData%\OptiTrack\Motive（OptiTrack
      Motive 预设与设备配置）本身三面零覆盖——
      卸载递归删连带删偏好、配置、预设与设备
      配置，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Kinovea') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Vicon') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Qualisys') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\OptiTrack\Motive') or
    { 医学影像 DICOM 查看与分割软件数据根精确同拒
      （第二百九十批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\RadiAnt（RadiAnt DICOM 查看器
      设置与 PACS 节点）、%APPDATA%\MicroDicom
      （MicroDicom 设置与影像缓存索引）、
      %APPDATA%\ITK-SNAP（ITK-SNAP 分割预设
      与工作区）与 %APPDATA%\NA-MIC（3D Slicer
      扩展与模块配置）本身三面零覆盖——卸载
      递归删连带删设置、节点、索引、预设与
      配置，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\RadiAnt') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\MicroDicom') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ITK-SNAP') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\NA-MIC') or
    { 水文与水动力模拟软件数据根精确同拒
      （第二百九十一批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\EPASWMM（EPA SWMM 个人设置）、
      %APPDATA%\DHI\MIKE+（MIKE+ 用户偏好与
      背景地图缓存）、%LOCALAPPDATA%\HEC
      （HEC-RAS Mapper 地图设置与网络地图定义）
      与 %APPDATA%\Deltares（Deltares
      CoDeS/Delft3D 模型工作目录与设置）本身
      三面零覆盖——卸载递归删连带删设置、偏好、
      缓存与模型工作目录，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\EPASWMM') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\DHI\MIKE+') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\HEC') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Deltares') or
    { 工业自动化 PLC 编程软件数据根精确同拒
      （第二百九十二批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\CODESYS（CODESYS IDE 设置、配置
      档案与编辑器布局）、
      %APPDATA%\Siemens\Automation（TIA Portal
      用户设置与用户 Add-In）、
      %LOCALAPPDATA%\Rockwell Automation（Studio
      5000 模板、启动器与激活数据）与
      %APPDATA%\Beckhoff（TwinCAT 库仓库与
      EtherCAT 缓存）本身三面零覆盖——卸载递归
      删连带删设置、档案、库与激活数据，再无
      恢复。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\CODESYS') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Siemens\Automation') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Rockwell Automation') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Beckhoff') or
    { CAE 工程仿真软件数据根精确同拒
      （第二百九十三批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\Ansys（Ansys 各版用户设置与 HPC
      许可偏好，官方 Licensing Guide A 级）、
      %USERPROFILE%\.comsol（COMSOL 各版偏好目录
      与 Model Manager 服务器设置/日志，官方文档
      A 级）、%LOCALAPPDATA%\CD-adapco（Simcenter
      STAR-CCM+ 各版用户设置与已存服务器配置，
      Siemens 官方社区支持文 B 级）与
      %LOCALAPPDATA%\MSC\MSC_Apex（MSC Apex
      配置，用户设置/调色板/日志指向，Cadence
      厂商社区 B 级）本身三面零覆盖——卸载递归
      删连带删设置、偏好与配置，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Ansys') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.comsol') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\CD-adapco') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\MSC\MSC_Apex') or
    { 结构工程分析设计软件数据根精确同拒
      （第二百九十四批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Computers and Structures
      （ETABS/SAP2000 各版用户设置子目录，CSI
      官方 ReadMe A 级）、
      %LOCALAPPDATA%\Bentley\Engineering
      （STAAD.Pro 各版 Default 界面定制/最近
      文件/截面映射，Bentley 官方 KB A 级）、
      %LOCALAPPDATA%\Dlubal（RFEM 6/RSTAB 9
      工作目录与 configs，Dlubal 官方 KB A 级）
      与 %LOCALAPPDATA%\SCIA（SCIAEngineer 各版
      User.config 热键/布局，SCIA 官方 FAQ
      A 级）本身三面零覆盖——卸载递归删连带
      删设置、定制与配置，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Computers and Structures') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Bentley\Engineering') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Dlubal') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\SCIA') or
    { 机械CAD设计软件数据根精确同拒
      （第二百九十五批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\SOLIDWORKS（SOLIDWORKS 各版
      子目录日志与应用数据，SOLIDWORKS 官方站
      A 级）、%APPDATA%\PTC（Creo Parametric
      ProENGINEER\Wildfire\.wf\.Settings 界面
      定制与 mapkeys，PTC 官方 Help A 级）、
      %APPDATA%\DassaultSystemes（CATIA/
      3DEXPERIENCE CATSettings 用户偏好与定制，
      Dassault 官方社区 A 级）与
      %APPDATA%\Bricsys（BricsCAD 各版
      RoamableRootFolder 定制/绘图样式/支持
      文件，Bricsys 官方 Help A 级）本身三面
      零覆盖——卸载递归删连带删设置、定制与
      支持文件，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SOLIDWORKS') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PTC') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\DassaultSystemes') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Bricsys') or
    { 3D动画与影视制作软件数据根精确同拒
      （第二百九十六批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\Maxon（Cinema 4D 各版偏好/布局/
      快捷键/插件/userrepository 用户资产库，Maxon
      官方 support KB A 级）、
      %LOCALAPPDATA%\Autodesk\3dsMax（3ds Max
      各年/语言版用户数据与启动脚本，Autodesk
      官方 Help A 级）、%LOCALAPPDATA%\Reallusion
      （iClone/Character Creator 日志与
      RLDownloads 下载件，Reallusion 官方论坛
      A 级）与 %APPDATA%\Luxology（Modo 配置/
      Configs/Scripts，Foundry 官方 support
      A 级）本身三面零覆盖——卸载递归删连带删
      设置、定制与用户资产，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Maxon') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Autodesk\3dsMax') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Reallusion') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Luxology') or
    { 音频插件与混音软件数据根精确同拒
      （第二百九十七批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\FabFilter（Twin/Timeless/Saturn
      等各插件 Component Presets 分段预设，
      FabFilter 官方 help A 级）、
      %APPDATA%\Universal Audio（UAD 偏好与
      Console Sessions 会话，Universal Audio
      官方 help A 级）、%APPDATA%\Waves Audio
      （Waves 插件 Preferences/Caches，Waves
      官方 support A 级）与
      %APPDATA%\Valhalla DSP, LLC（ValhallaRoom/
      ValhallaUberMod User Presets 用户预设，
      Valhalla DSP 官方 support/FAQ A 级）本身
      三面零覆盖——卸载递归删连带删预设、会话
      与设置，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\FabFilter') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Universal Audio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Waves Audio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Valhalla DSP, LLC') or
    { 母带效果与虚拟乐器软件数据根精确同拒
      （第二百九十八批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\IK Multimedia（TONEX 等各产品
      Settings 设置与日志，IK Multimedia 官方
      forum/support A 级）、%APPDATA%\iZotope
      （Ozone Matching EQ 快照等各产品数据，
      iZotope 官方 support A 级）、
      %APPDATA%\Softube（Console 1 User Presets
      用户预设，Softube 官方 user manual A 级）与
      %APPDATA%\MeldaProduction（各插件 .presets
      预设与设置/配置，MeldaProduction 官方
      documentation A 级）本身三面零覆盖——卸载
      递归删连带删预设与设置，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\IK Multimedia') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\iZotope') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Softube') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\MeldaProduction') or
    { DAW与虚拟乐器软件数据根精确同拒
      （第二百九十九批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\Cakewalk（SONAR 各版用户数据
      文件夹，Cakewalk 官方 knowledge base
      A 级）、%APPDATA%\Celemony Software GmbH
      （Melodyne preferences 偏好文件，Celemony
      官方 helpcenter A 级）、%APPDATA%\Spitfire
      Audio（Settings 设置与 spitfire.properties，
      Spitfire Audio 官方 support/手册 A 级）与
      %ProgramData%\Kilohearts（插件工厂内容与
      预设等必需文件，Kilohearts 官方 docs A 级）
      本身三面零覆盖——卸载递归删连带删用户
      数据、偏好、设置与内容，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Cakewalk') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Celemony Software GmbH') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Spitfire Audio') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Kilohearts') or
    { 虚拟乐器与插件预设软件数据根精确同拒
      （第三百批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %ProgramData%\Arturia（Presets 工厂/用户
      预设与 db.db3 预设索引，Arturia 官方
      support FAQ A 级）、%ProgramData%\
      Spectrasonics（STEAM/SAGE 音色库默认
      位置，Spectrasonics 官方 knowledgebase
      A 级）、%ProgramData%\Slate Digital
      （各插件 Presets 预设文件，Slate Digital
      官方 support A 级）与 %APPDATA%\Toontrack
      （EZdrummer/Superior3 的 MidiDB MIDI
      数据库，Toontrack 官方 forum 技术顾问
      A 级）本身三面零覆盖——卸载递归删连带
      删预设、音色库与 MIDI 数据库，再无
      恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Arturia') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Spectrasonics') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Slate Digital') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Toontrack') or
    { 吉他与插件预设软件数据根精确同拒
      （第三百零一批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %ProgramData%\Neural DSP（各插件 Preset
      Files 预设文件，Neural DSP 官方 user
      manual A 级）、%APPDATA%\Overloud
      （TH-U 应用数据与预设库，Cakewalk
      官方 help A 级）、%ProgramData%\
      UnfilteredAudio（Battalion 工厂预设与
      Sample Library 采样库，Unfiltered Audio
      官方 FAQ A 级）与 %APPDATA%\Two notes
      Audio Engineering（Torpedo 虚拟箱体
      Cabinets，Two notes 官方 wiki manual
      A 级）本身三面零覆盖——卸载递归删连带
      删预设、采样库与虚拟箱体，再无
      恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Neural DSP') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Overloud') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\UnfilteredAudio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Two notes Audio Engineering') or
    { 音频插件预设软件数据根精确同拒
      （第三百零二批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\PositiveGrid（BIAS Amp2
      设置文件，Positive Grid 官方 help
      A 级）、%APPDATA%\Wavesfactory
      （Equalizer 预设与手册，Wavesfactory
      官方 user manual A 级）、%APPDATA%\
      UnitedPlugins（插件预设，UnitedPlugins
      官方 documentation A 级）与 %APPDATA%\
      Audiaire（Zenith 预设，Audiaire 官方
      user manual A 级）本身三面零覆盖——
      卸载递归删连带删设置与预设，再无
      恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PositiveGrid') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Wavesfactory') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\UnitedPlugins') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Audiaire') or
    { 模块与插件预设软件数据根精确同拒
      （第三百零三批 C，同 zip PS1 两 Assert
      %APPDATA%\Kuassa（Amplifikation 设置
      文件，Kuassa 用户手册 A 级）、%APPDATA%\
      Voltage（Voltage Modular 模块预设，
      Cherry Audio 官方 docs A 级）、%APPDATA%\
      Cableguys（ShaperBox 预设，预设包指南
      B 级）与 %APPDATA%\Sound Particles
      （Space Controller 用户预设，用户手册
      B 级）本身三面零覆盖——卸载递归删
      连带删设置与预设，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Kuassa') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Voltage') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Cableguys') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Sound Particles') or
    { 母带插件预设软件数据根精确同拒
      （第三百零四批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\Voxengo（插件设置与预设文件，
      Voxengo 官方用户指南 A 级）、%APPDATA%\
      Klanghelm（DC8C3 用户预设，Klanghelm
      官方手册 A 级）、%APPDATA%\Acon Digital
      （处理器用户预设，Acon Digital 官方指南
      A 级）与 %APPDATA%\Tokyo Dawn Labs
      （TDR SlickEQ M 配置文件，社区实测记录
      B 级）本身三面零覆盖——卸载递归删
      连带删设置与预设，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Voxengo') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Klanghelm') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Acon Digital') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Tokyo Dawn Labs') or
    { 音频插件预设与授权软件数据根精确同拒
      （第三百零五批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\Plugin Alliance（PA 授权
      文件夹，Plugin Alliance 官方支持 A 级）、
      %APPDATA%\D16 Group（Sigmund/LuSH-101
      预设，D16 官方手册 A 级）、%APPDATA%\
      Sonarworks（SoundID VoiceAI 预设资产与
      设置，Sonarworks 官方支持 A 级；
      LOCALAPPDATA 子目录已拒不覆盖此根）与
      %APPDATA%\H9 Control（H9 用户预设与
      预设列表，Eventide 官方论坛记录 B 级）
      本身三面零覆盖——卸载递归删连带删
      授权、预设与设置，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Plugin Alliance') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\D16 Group') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Sonarworks') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\H9 Control') or
    { 音频插件用户预设软件数据根精确同拒
      （第三百零六批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %PUBLIC%\Documents\Soundtoys
      （Soundtoys 5 工厂/用户预设，Soundtoys
      官方支持 A 级）、Documents\UVI
      （Falcon User Presets 用户预设，UVI
      官方手册 A 级）、Documents\Blue Cat
      Audio（各插件 Presets 用户预设与
      Skins，Blue Cat Audio 官方手册 A 级）
      与 Documents\PSPaudioware.com（User
      Presets 用户预设，PSP 官方手册镜像
      记录 B 级）本身三面零覆盖——卸载递归
      删连带删用户预设与皮肤，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%PUBLIC}') +
      '\Documents\Soundtoys') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\UVI') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Blue Cat Audio') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\PSPaudioware.com') or
    { 音频插件预设与偏好软件数据根精确同拒
      （第三百零七批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\KORG（wavestate/modwave/
      multi-poly native 偏好文件，KORG 官方
      支持 A 级）、%APPDATA%\SynchroArts
      （Revoice Pro APT/Doubler 用户预设与
      会话模板，Synchro Arts 官方手册 A 级）、
      %APPDATA%\NUGEN Audio（Paragon 用户
      预设，NUGEN cookbook 记录 B 级）与
      %APPDATA%\Modartt（Pianoteq 用户预设
      与 MIDI 映射，Modartt 官方论坛记录
      B 级）本身三面零覆盖——卸载递归删
      连带删用户预设、模板与偏好，再无
      恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\KORG') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SynchroArts') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\NUGEN Audio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Modartt') or
    { 音频插件厂商预设软件数据根精确同拒
      （第三百零八批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\Cytomic（The Glue/The Drop
      预设与 Settings 设置，卸载残留记录
      B 级）、%APPDATA%\LiquidSonics
      （Seventh Heaven Professional User
      Presets 用户预设，评测记录 B 级）、
      Documents\Sugar Bytes（各插件 Presets
      工厂/用户预设，Sugar Bytes 官方手册
      A 级）与 Documents\Sonnox（Oxford
      用户预设 Presets，Sonnox 官方支持
      A 级）本身三面零覆盖——卸载递归删
      连带删用户预设与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Cytomic') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\LiquidSonics') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Sugar Bytes') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Sonnox') or
    { 模拟器用户数据根精确同拒（第三百零九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\iRacing（setups/replays/paints，
      iRacing 官方支持 A 级）、
      Documents\Assetto Corsa（setups/replays）、
      Documents\Automobilista 2（setups）与
      Saved Games\DCS（config/missions）本身
      三面零覆盖——卸载递归删连带删用户调校
      与设置，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\iRacing') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Assetto Corsa') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Automobilista 2') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Saved Games\DCS') or
    { 影音创作用户数据根精确同拒（第三百一十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Adobe\Premiere Pro
      （auto-save/previews）、%APPDATA%\
      Adobe\After Effects（settings）、
      %APPDATA%\Blackmagic Design\
      DaVinci Resolve（config/database）与
      Documents\Image-Line\FL Studio
      （projects/presets）本身三面零覆盖——
      卸载递归删连带删用户工程与设置，再无
      恢复。精确相等即危险；专用子目录照常
      放行。 }
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Adobe\Premiere Pro') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Adobe\After Effects') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Blackmagic Design\DaVinci Resolve') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Image-Line\FL Studio') or
    { 游戏开发书库用户数据根精确同拒（第三百一十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Unreal Projects（projects）、
      %LOCALAPPDATA%\UnrealEngine（derived
      data/config）、Documents\Calibre Library
      （books/metadata）与 %APPDATA%\calibre
      （settings/plugins）本身三面零覆盖——
      卸载递归删连带删用户工程与书库，再无
      恢复。精确相等即危险；专用子目录照常
      放行。 }
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Unreal Projects') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\UnrealEngine') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Calibre Library') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\calibre') or
    { Jupyterconda用户数据根精确同拒（第三百一十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %USERPROFILE%\.jupyter（config/kernels）、
      %APPDATA%\jupyter（runtime/config）、
      %USERPROFILE%\miniconda3 与
      %USERPROFILE%\anaconda3（envs/packages）
      本身三面零覆盖——卸载递归删连带删配置
      与整套 Python 环境，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.jupyter') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\jupyter') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\miniconda3') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\anaconda3') or
    { NavicatMobaXterm用户数据根精确同拒（第三百一十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Navicat（连接配置）、
      %APPDATA%\PremiumSoft\Navicat（设置）、
      Documents\MobaXterm（会话/宏）与
      %APPDATA%\MobaXterm（配置）
      本身三面零覆盖——卸载递归删连带删
      数据库/远程会话与凭证，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Navicat') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PremiumSoft\Navicat') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\MobaXterm') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\MobaXterm') or
    { ResolumevMix用户数据根精确同拒（第三百一十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Resolume Arena（演出工程）、
      %APPDATA%\Resolume Arena（偏好）、
      Documents\vMix（预设）与
      %APPDATA%\vMix（设置）
      本身三面零覆盖——卸载递归删连带删
      现场演出工程/预设与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Resolume Arena') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Resolume Arena') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\vMix') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\vMix') or
    { TouchDesignerMadMapper用户数据根精确同拒（第三百一十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Derivative（工程）、
      (userappdata)\Derivative（偏好）、
      Documents\MadMapper（演出）与
      (userappdata)\MadMapper（设置）
      本身三面零覆盖——卸载递归删连带删
      现场演出工程与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Derivative') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Derivative') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\MadMapper') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\MadMapper') or
    { BitwigReason用户数据根精确同拒（第三百一十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Bitwig Studio（工程）、
      (userappdata)\Bitwig Studio（设置）、
      Documents\Reason（歌曲）与
      (userappdata)\Reason（设置）
      本身三面零覆盖——卸载递归删连带删
      音乐工程与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Bitwig Studio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Bitwig Studio') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Reason') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Reason') or
    { KiCadEAGLE用户数据根精确同拒（第三百一十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\KiCad（工程）、
      (userappdata)\kicad（设置）、
      Documents\EAGLE（工程）与
      (userappdata)\Eagle（设置）
      本身三面零覆盖——卸载递归删连带删
      电路板工程与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\KiCad') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\kicad') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\EAGLE') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Eagle') or
    { AltiumDipTrace用户数据根精确同拒（第三百一十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Altium（工程）、
      (userappdata)\Altium（设置）、
      Documents\DipTrace（工程）与
      (userappdata)\DipTrace（设置）
      本身三面零覆盖——卸载递归删连带删
      电路板工程与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Altium') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Altium') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\DipTrace') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\DipTrace') or
    { OrCADEasyEDA用户数据根精确同拒（第三百一十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\OrCAD（工程）、
      (userappdata)\OrCAD（设置）、
      Documents\EasyEDA（工程）与
      (userappdata)\EasyEDA（设置）
      本身三面零覆盖——卸载递归删连带删
      电路板工程与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\OrCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\OrCAD') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\EasyEDA') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\EasyEDA') or
    { PADSZuken用户数据根精确同拒（第三百二十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\PADS（工程）、
      (userappdata)\PADS（设置）、
      Documents\Zuken（工程）与
      (userappdata)\Zuken（设置）
      本身三面零覆盖——卸载递归删连带删
      电路板工程与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\PADS') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PADS') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Zuken') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Zuken') or
    { XpeditionDesignSpark用户数据根精确同拒（第三百二十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Xpedition（工程）、
      (userappdata)\Xpedition（设置）、
      Documents\DesignSpark（工程）与
      (userappdata)\DesignSpark（设置）
      本身三面零覆盖——卸载递归删连带删
      电路板工程与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Xpedition') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Xpedition') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\DesignSpark') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\DesignSpark') or
    { AllegroPulsonix用户数据根精确同拒（第三百二十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Allegro（工程）、
      (userappdata)\Allegro（设置）、
      Documents\Pulsonix（工程）与
      (userappdata)\Pulsonix（设置）
      本身三面零覆盖——卸载递归删连带删
      电路板工程与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Allegro') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Allegro') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Pulsonix') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Pulsonix') or
    { CircuitMakerEPLAN用户数据根精确同拒（第三百二十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\CircuitMaker（工程）、
      (userappdata)\CircuitMaker（设置）、
      Documents\EPLAN（工程）与
      (userappdata)\EPLAN（设置）
      本身三面零覆盖——卸载递归删连带删
      电路板/电气工程与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\CircuitMaker') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\CircuitMaker') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\EPLAN') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\EPLAN') or
    { LibreCADQCAD用户数据根精确同拒（第三百二十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\LibreCAD（图纸）、
      (userappdata)\LibreCAD（设置）、
      Documents\QCAD（图纸）与
      (userappdata)\QCAD（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 图纸与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\LibreCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\LibreCAD') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\QCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\QCAD') or
    { DraftSightZWCAD用户数据根精确同拒（第三百二十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\DraftSight（图纸）、
      (userappdata)\DraftSight（设置）、
      Documents\ZWCAD（图纸）与
      (userappdata)\ZWCAD（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 图纸与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\DraftSight') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\DraftSight') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\ZWCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ZWCAD') or
    { nanoCADSolidWorks用户数据根精确同拒（第三百二十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\nanoCAD（图纸）、
      (userappdata)\nanoCAD（设置）、
      Documents\SolidWorks（图纸）与
      (userappdata)\SolidWorks（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 图纸与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\nanoCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\nanoCAD') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\SolidWorks') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SolidWorks') or
    { GstarCADCAXA用户数据根精确同拒（第三百二十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\GstarCAD（图纸）、
      (userappdata)\GstarCAD（设置）、
      Documents\CAXA（图纸）与
      (userappdata)\CAXA（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 图纸与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\GstarCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GstarCAD') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\CAXA') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\CAXA') or
    { AutoCADArchiCAD用户数据根精确同拒（第三百二十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\AutoCAD（图纸）、
      (userappdata)\AutoCAD（设置）、
      Documents\ArchiCAD（图纸）与
      (userappdata)\ArchiCAD（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 图纸与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\AutoCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\AutoCAD') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\ArchiCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ArchiCAD') or
    { RhinoFusion360用户数据根精确同拒（第三百二十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Rhino（模型）、
      (userappdata)\Rhino（设置）、
      Documents\Fusion360（模型）与
      (userappdata)\Fusion360（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 模型与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Rhino') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Rhino') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Fusion360') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Fusion360') or
    { SolidEdgeInventor用户数据根精确同拒（第三百三十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\SolidEdge（模型）、
      (userappdata)\SolidEdge（设置）、
      Documents\Inventor（模型）与
      (userappdata)\Inventor（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 模型与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\SolidEdge') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SolidEdge') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Inventor') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Inventor') or
    { CATIACreo用户数据根精确同拒（第三百三十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\CATIA（模型）、
      (userappdata)\CATIA（设置）、
      Documents\Creo（模型）与
      (userappdata)\Creo（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 模型与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\CATIA') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\CATIA') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Creo') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Creo') or
    { NXZW3D用户数据根精确同拒（第三百三十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\NX（模型）、
      (userappdata)\NX（设置）、
      Documents\ZW3D（模型）与
      (userappdata)\ZW3D（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 模型与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\NX') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\NX') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\ZW3D') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ZW3D') or
    { TurboCADIronCAD用户数据根精确同拒（第三百三十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\TurboCAD（图纸）、
      (userappdata)\TurboCAD（设置）、
      Documents\IronCAD（模型）与
      (userappdata)\IronCAD（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 图纸、模型与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\TurboCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\TurboCAD') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\IronCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\IronCAD') or
    { AlibreKeyCreator用户数据根精确同拒（第三百三十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Alibre（模型）、
      (userappdata)\Alibre（设置）、
      Documents\KeyCreator（模型）与
      (userappdata)\KeyCreator（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 模型、图纸与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Alibre') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Alibre') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\KeyCreator') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\KeyCreator') or
    { MastercamGibbsCAM用户数据根精确同拒（第三百三十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Mastercam（模型）、
      (userappdata)\Mastercam（设置）、
      Documents\GibbsCAM（模型）与
      (userappdata)\GibbsCAM（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Mastercam') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Mastercam') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\GibbsCAM') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GibbsCAM') or
    { PowerMillFeatureCAM用户数据根精确同拒（第三百三十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\PowerMill（模型）、
      (userappdata)\PowerMill（设置）、
      Documents\FeatureCAM（模型）与
      (userappdata)\FeatureCAM（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\PowerMill') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PowerMill') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\FeatureCAM') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\FeatureCAM') or
    { ESPRITEdgecam用户数据根精确同拒（第三百三十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\ESPRIT（模型）、
      (userappdata)\ESPRIT（设置）、
      Documents\Edgecam（模型）与
      (userappdata)\Edgecam（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\ESPRIT') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ESPRIT') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Edgecam') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Edgecam') or
    { SolidCAMCAMWorks用户数据根精确同拒（第三百三十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\SolidCAM（模型）、
      (userappdata)\SolidCAM（设置）、
      Documents\CAMWorks（模型）与
      (userappdata)\CAMWorks（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\SolidCAM') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SolidCAM') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\CAMWorks') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\CAMWorks') or
    { hyperMILLWorkNC用户数据根精确同拒（第三百三十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\hyperMILL（模型）、
      (userappdata)\hyperMILL（设置）、
      Documents\WorkNC（模型）与
      (userappdata)\WorkNC（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\hyperMILL') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\hyperMILL') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\WorkNC') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\WorkNC') or
    { TebisCimatron用户数据根精确同拒（第三百四十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Tebis（模型）、
      (userappdata)\Tebis（设置）、
      Documents\Cimatron（模型）与
      (userappdata)\Cimatron（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Tebis') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Tebis') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Cimatron') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Cimatron') or
    { VISIAlphacam用户数据根精确同拒（第三百四十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\VISI（模型）、
      (userappdata)\VISI（设置）、
      Documents\Alphacam（模型）与
      (userappdata)\Alphacam（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\VISI') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\VISI') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Alphacam') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Alphacam') or
    { TopSolidSURFCAM用户数据根精确同拒（第三百四十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\TopSolid（模型）、
      (userappdata)\TopSolid（设置）、
      Documents\SURFCAM（模型）与
      (userappdata)\SURFCAM（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\TopSolid') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\TopSolid') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\SURFCAM') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SURFCAM') or
    { SprutCAMDeskProto用户数据根精确同拒（第三百四十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\SprutCAM（模型）、
      (userappdata)\SprutCAM（设置）、
      Documents\DeskProto（模型）与
      (userappdata)\DeskProto（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\SprutCAM') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SprutCAM') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\DeskProto') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\DeskProto') or
    { BobCADArtCAM用户数据根精确同拒（第三百四十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\BobCAD（模型）、
      {userappdata}\BobCAD（设置）、
      Documents\ArtCAM（模型）与
      {userappdata}\ArtCAM（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\BobCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\BobCAD') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\ArtCAM') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ArtCAM') or
    { CarvecoSheetCAM用户数据根精确同拒（第三百四十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Carveco（模型）、
      {userappdata}\Carveco（设置）、
      Documents\SheetCAM（模型）与
      {userappdata}\SheetCAM（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Carveco') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Carveco') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\SheetCAM') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SheetCAM') or
    { 盘根系统托管根精确同拒（第一百四十八批 C）：见
      IsDriveRootSystemDir，托管根本身不是专用目录，
      卸载候选同剔。系统盘升级暂存根精确同拒（第一百四十九
      批 C）：同 helper 系统盘支，暂存/回滚根本身不是专用
      目录，卸载候选同剔。 }
    IsDriveRootSystemDir(Full);
end;

{ 程序目录危险根判定（第一百二十五批 C，同 zip PS1
  Assert-SafeInstallDir、NSI JarvisGuardInstDir）：24C 程序目录
  护栏只落另两面，本面向导目录页与 PrepareToInstall 从无此
  拒绝——/DIR=D:\（数据改选别盘）、/DIR=C:\Windows\...、
  %USERPROFILE%/桌面/文档/LOCALAPPDATA/APPDATA/TEMP 本身、
  Program Files 本身、D:\JarvisData 树内（数据改选别处）全
  放行装成，程序文件散落共享根、InstallDelete 整树清
  程序目录下 sidecar/go-engine/runtime-node/ui2-workbench 等子目录
  （共享根下同名用户目录连带删），登记该位置后换面 zip/NSI
  覆盖升级又被另两面护栏挡死、无受支持升级路径。程序目录
  必须是专用目录：盘根/相对/盘符相对/UNC、数据目录与
  Windows/System32 整树、Program Files 与用户目录根精确集
  一律拒绝（子目录如 Program Files\Jarvis、桌面\Jarvis
  放行）。 }
function IsDangerousProgramDir(const Dir: String): Boolean;
var
  Full: String;
begin
  Full := TrimTrailingSlash(Dir);
  Result :=
    (Length(Full) <= 3) or
    (ExtractFileDrive(Full) = '') or
    { 连续反斜杠同拒（第一百二十九批 C）：卸载候选双斜杠登记不得绕删树护栏。 }
    (Pos('\\', Copy(Full, 3, Length(Full))) > 0) or
    { 正斜杠同拒（第一百三十批 C）：卸载候选混写登记不得绕删树护栏。 }
    (Pos('/', Full) > 0) or
    { 点段同拒（第一百三十一批 C）：卸载候选点段登记不得绕删树护栏。 }
    HasDotSegment(Full) or
    { 尾点/尾空格段同拒（第一百三十六批 C）：卸载候选尾点尾空格登记不得绕删树护栏。 }
    HasTrailingDotOrSpaceSegment(Full) or
    { 8.3 短名别名段同拒（第一百三十七批 C）：卸载候选短名登记不得绕删树护栏。 }
    HasShortNameSegment(Full) or
    (Copy(Full, 1, 2) = '\\') or
    (Copy(Full, 3, 1) <> '\') or
    IsSameOrChildDir(Full, 'D:\JarvisData') or
    IsSameOrChildDir(Full, ExpandConstant('{win}')) or
    IsSameOrChildDir(Full, ExpandConstant('{sys}')) or
    SameDir(Full, ExpandConstant('{commonpf}')) or
    SameDir(Full, ExpandConstant('{commonpf32}')) or
    SameDir(Full, ExpandConstant('{commonpf64}')) or
    SameDir(Full, ExpandConstant('{%USERPROFILE}')) or
    SameDir(Full, ExpandConstant('{userdocs}')) or
    SameDir(Full, ExpandConstant('{userdesktop}')) or
    SameDir(Full, ExpandConstant('{localappdata}')) or
    SameDir(Full, ExpandConstant('{userappdata}')) or
    SameDir(Full, ExpandConstant('{tmp}')) or
    { 共享系统根精确同拒（第一百三十八批 C，同 zip PS1
      Assert-SafeInstallDir、NSI JarvisGuardInstDir）：125C
      精确根集只列 Program Files 与用户目录根，%ProgramData%、
      profiles 根（USERPROFILE 父目录，通常 C:\Users）与
      %PUBLIC%（C:\Users\Public）三面全漏——程序目录选共享
      根全放行，程序文件散落共享树、InstallDelete 整树清其
      子目录，登记该位置后卸载递归删整棵共享树。精确相等即
      危险；专用子目录（ProgramData\Jarvis、Public\Jarvis）
      照常放行，规范存量登记不误伤。 }
    SameDir(Full, ExpandConstant('{commonappdata}')) or
    SameDir(Full, ExpandConstant('{%PUBLIC}')) or
    SameDir(Full, ExtractFileDir(ExpandConstant('{%USERPROFILE}'))) or
    { 旧式 profile 别名根精确同拒（第一百三十九批 C，同 zip PS1
      两 Assert 精确根集、NSI JarvisRejectSharedRootExact）：
      138C 拒 profiles 根/Public/ProgramData 本身、124C/125C 拒
      profile/文档/桌面/APPDATA/LOCALAPPDATA 本身，但 Windows
      兼容 junction 别名三面零覆盖——系统盘 Documents and
      Settings 即 profiles 根、其下 profile 叶名即 USERPROFILE
      本身、profiles 根下 Default 是模板 profile（账号库与 Key
      落模板会被每个新建用户继承）、Default User 是其 junction
      别名、USERPROFILE 下 Application Data/Local Settings
      （含其 Application Data）/My Documents 即 APPDATA/
      LOCALAPPDATA/文档。别名根选作程序/数据/备份目录装进别名
      指向的共享/用户树，登记/marker 指别名根时卸载候选照常摆
      到 DelTree 确认前连带整树。精确相等即危险；专用子目录
      （Application Data\JarvisData 等）照常放行。 }
    SameDir(Full, ExtractFileDrive(ExpandConstant('{win}')) +
      '\Documents and Settings') or
    SameDir(Full, ExtractFileDrive(ExpandConstant('{win}')) +
      '\Documents and Settings\' +
      ExtractFileName(ExpandConstant('{%USERPROFILE}'))) or
    SameDir(Full, ExtractFileDir(ExpandConstant('{%USERPROFILE}')) +
      '\Default') or
    SameDir(Full, ExtractFileDir(ExpandConstant('{%USERPROFILE}')) +
      '\Default User') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Application Data') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Local Settings') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Local Settings\Application Data') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\My Documents') or
    { 用户内容根精确同拒（第一百四十批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：124C/125C 拒
      profile/文档/桌面/APPDATA/LOCALAPPDATA 本身、138C 拒共享
      根、139C 拒旧式别名根，但同类用户内容已知文件夹
      Downloads/Pictures/Music/Videos 本身三面零覆盖——选作
      程序/数据/备份目录，文件散落下载与媒体整树、账号库与
      Key 混进用户内容，登记/marker 指内容根时卸载候选照常摆
      到 DelTree 确认前连带删全部下载与媒体。精确相等即危险；
      专用子目录（Downloads\JarvisData 等）照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Downloads') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Pictures') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Music') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Videos') or
    { AppData 容器根精确同拒（第一百四十一批 C，同 zip PS1 两
      Assert 精确根集、NSI JarvisRejectSharedRootExact）：125C
      拒 APPDATA（Roaming）/LOCALAPPDATA（Local）本身、138C 拒
      共享根、139C 拒旧式别名根、140C 拒用户内容根，但二者父
      容器 USERPROFILE 下 AppData 与其下 LocalLow 三面零覆盖
      ——程序目录选容器根，程序文件散落全部应用数据容器、
      InstallDelete 整树清其子目录，登记该位置后卸载递归删
      整棵 AppData 连带全部应用数据。精确相等即危险；专用子
      目录（AppData\Jarvis 等）照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\AppData') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\AppData\LocalLow') or
    { OneDrive 同步根精确同拒（第一百四十二批 C，同 zip PS1 两
      Assert 精确根集、NSI JarvisRejectSharedRootExact）：141C
      拒 AppData 容器根、140C 拒用户内容根，但 OneDrive 同步根
      （OneDrive/OneDriveConsumer/OneDriveCommercial 环境根与
      USERPROFILE 下 OneDrive）三面零覆盖——选作程序/数据/备份
      目录，文件散落同步根、账号库与 Key 同步上云、按需占位与
      同步冲突混入运行树，登记/marker 指同步根时卸载候选照常
      摆到 DelTree 确认前连带删整棵同步树且删除经同步传播到
      云端与其余设备。环境根缺失展开为空串不误拒。精确相等即
      危险；专用子目录（OneDrive\JarvisData 等）照常放行。 }
    SameDir(Full, ExpandConstant('{%OneDrive}')) or
    SameDir(Full, ExpandConstant('{%OneDriveConsumer}')) or
    SameDir(Full, ExpandConstant('{%OneDriveCommercial}')) or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\OneDrive') or
    { 开始菜单/启动 shell 根与 All Users 别名根精确同拒（第一百四十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI JarvisRejectSharedRootExact）：
      138C 拒 ProgramData 本身、139C 拒旧式 junction 别名、142C 拒
      OneDrive 同步根，但 profiles 根下 All Users（junction 即
      ProgramData 本身）与 Documents and Settings\All Users 别名拼写、
      用户/全用户 Start Menu/Programs/Startup 已知文件夹根本身三面零
      覆盖——选作程序/数据/备份目录，文件散落开始菜单整树、Startup 下
      可执行件每次登录自动运行、账号库与 Key 混进 shell 树，登记
      /marker 指 shell 根时卸载候选照常摆到 DelTree 确认前连带删全部
      开始菜单快捷方式与启动项。精确相等即危险；专用子目录
      （Programs\Jarvis、All Users\JarvisData 等）照常放行。 }
    SameDir(Full, ExtractFileDir(ExpandConstant('{%USERPROFILE}')) +
      '\All Users') or
    SameDir(Full, ExtractFileDrive(ExpandConstant('{win}')) +
      '\Documents and Settings\All Users') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Windows\Start Menu') or
    SameDir(Full, ExpandConstant('{userprograms}')) or
    SameDir(Full, ExpandConstant('{userstartup}')) or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\Start Menu') or
    SameDir(Full, ExpandConstant('{commonprograms}')) or
    SameDir(Full, ExpandConstant('{commonstartup}')) or
    { Public/全用户内容根精确同拒（第一百四十四批 C，同 zip PS1 两
      Assert 精确根集、NSI JarvisRejectSharedRootExact）：138C 拒
      %PUBLIC% 本身、140C 拒用户内容根、143C 拒 common Start Menu，
      但 %PUBLIC% 下 Desktop（全用户桌面）/Documents/Downloads/
      Pictures/Music/Videos 已知文件夹根本身三面零覆盖——选作程序
      /数据/备份目录，文件散落全用户共享内容树、账号库与 Key 对
      本机所有用户可读可写，登记/marker 指公共内容根时卸载候选
      照常摆到 DelTree 确认前连带删全用户桌面与共享媒体。精确相
      等即危险；专用子目录（Public\Documents\JarvisData 等）
      照常放行。 }
    SameDir(Full, ExpandConstant('{%PUBLIC}') + '\Desktop') or
    SameDir(Full, ExpandConstant('{%PUBLIC}') + '\Documents') or
    SameDir(Full, ExpandConstant('{%PUBLIC}') + '\Downloads') or
    SameDir(Full, ExpandConstant('{%PUBLIC}') + '\Pictures') or
    SameDir(Full, ExpandConstant('{%PUBLIC}') + '\Music') or
    SameDir(Full, ExpandConstant('{%PUBLIC}') + '\Videos') or
    { 用户已知文件夹剩余根精确同拒（第一百四十五批 C，同 zip PS1 两
      Assert 精确根集、NSI JarvisRejectSharedRootExact）：124C/125C
      拒 profile/Documents/Desktop/AppData 根、140C 拒 Downloads/
      Pictures/Music/Videos、144C 拒 Public 六子根，但 (%USERPROFILE)
      下 Contacts/Favorites/Links/Saved Games/Searches/3D Objects
      已知文件夹剩余根本身三面零覆盖——选作程序/数据/备份目录，
      文件散落联系人/收藏夹/存档整树、账号库与 Key 混进用户内容，
      登记/marker 指剩余根时卸载候选照常摆到 DelTree 确认前连带
      删全部联系人、收藏夹与游戏存档。精确相等即危险；专用子目录
      （Favorites\JarvisData 等）照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') + '\Contacts') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') + '\Favorites') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') + '\Links') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') + '\Saved Games') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') + '\Searches') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') + '\3D Objects') or
    { shell状态根精确同拒（第一百四十六批 C，同 zip PS1 两
      Assert 精确根集、NSI JarvisRejectSharedRootExact）：143C
      拒开始菜单/启动 shell 根、145C 拒已知文件夹剩余根，但漫游
      shell 状态已知文件夹根 (userappdata) 下 Microsoft\Windows\
      SendTo/Recent/Templates/Network Shortcuts/Printer Shortcuts、
      Microsoft\Internet Explorer\Quick Launch 与全用户
      (commonappdata)\Microsoft\Windows\Templates 本身三面零
      覆盖——选作程序/数据/备份目录，文件散落发送到/最近文档/
      模板/网络与打印机快捷方式/快速启动整树、账号库与 Key 混进
      漫游 shell 状态，登记/marker 指状态根时卸载候选照常摆到
      DelTree 确认前连带删全部最近文档快捷方式、模板、发送到
      目标与任务栏固定项。精确相等即危险；专用子目录
      （SendTo\JarvisData 等）照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Windows\SendTo') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Windows\Recent') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Windows\Templates') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Windows\Network Shortcuts') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Windows\Printer Shortcuts') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Internet Explorer\Quick Launch') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\Templates') or
    { 本地shell缓存根精确同拒（第一百四十七批 C，同 zip PS1 两
      Assert 精确根集、NSI JarvisRejectSharedRootExact）：146C
      拒漫游 shell 状态根、143C 拒开始菜单根，但本地 shell/浏
      览器缓存已知文件夹根 (localappdata) 下 Microsoft\Windows\
      INetCache/INetCookies/History/WebCache/Explorer/
      Temporary Internet Files 与漫游 (userappdata)\Microsoft\
      Windows\Cookies 本身三面零覆盖——选作程序/数据/备份目
      录，文件散落浏览器缓存/历史/cookies/缩略图缓存整树、账
      号库与 Key 落在磁盘清理与缓存清除例行清空的树里，登记/
      marker 指缓存根时卸载候选照常摆到 DelTree 确认前连带删
      全部浏览历史、cookies 与缓存。精确相等即危险；专用子目
      录（INetCache\JarvisData 等）照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\INetCache') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\INetCookies') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\History') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\WebCache') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\Explorer') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\Temporary Internet Files') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Windows\Cookies') or
    { per-user应用容器根精确同拒（第一百五十批 C，同 zip PS1 两
      Assert 精确根集、NSI JarvisRejectSharedRootExact）：147C
      拒本地 shell 缓存根、124C/125C 拒 LOCALAPPDATA 本身，但其
      下 per-user 应用容器根 Programs（per-user 版 Program
      Files、默认回退程序目录的父目录）/Packages（MSIX/UWP
      per-user 包数据容器）/Microsoft\WindowsApps（应用执行
      别名根）本身三面零覆盖——选作程序/数据/备份目录，文件散
      落全部 per-user 应用与 Store 包数据整树，登记/marker 指
      容器根时卸载候选照常摆到 DelTree 确认前连带删全部
      per-user 程序与包数据。精确相等即危险；专用子目录
      （Programs\Jarvis 默认回退、Packages\JarvisData 等）
      照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Programs') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Packages') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\WindowsApps') or
    { Microsoft厂商容器根精确同拒（第一百五十一批 C，同 zip
      PS1 两 Assert 精确根集、NSI JarvisRejectSharedRootExact）：
      历批拒厂商容器下的 shell 根（开始菜单143C、shell状态
      146C、本地shell缓存147C、WindowsApps150C）与 AppData/
      ProgramData 容器本身，但 Microsoft厂商容器根
      %APPDATA%\Microsoft（漫游）/%LOCALAPPDATA%\Microsoft
      （本地）/%ProgramData%\Microsoft（全用户）本身三面
      零覆盖——选作程序/数据/备份目录，文件散落 Office/
      Teams/Edge/shell 状态等全部 Microsoft 应用数据整树，
      登记/marker 指容器根时卸载候选照常摆到 DelTree 确认前
      连带删全部。精确相等即危险；专用子目录
      （Microsoft\JarvisData）照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft') or
    { Windows凭据密钥库根精确同拒（第一百五十二批 C，同 zip
      PS1 两 Assert 精确根集、NSI JarvisRejectSharedRootExact）：
      151C 拒 Microsoft厂商容器根本身，但其下凭据密钥库根
      %APPDATA%\Microsoft\Credentials 与
      %LOCALAPPDATA%\Microsoft\Credentials（凭据管理器）、
      %APPDATA%\Microsoft\Protect（DPAPI 主密钥）、
      %APPDATA%\Microsoft\Crypto 与
      %ProgramData%\Microsoft\Crypto（RSA/DSS 用户与机器
      密钥）、%LOCALAPPDATA%\Microsoft\Vault 与
      %ProgramData%\Microsoft\Vault（Windows Vault）本身
      三面零覆盖——选作程序/数据/备份目录，文件散落凭据/
      密钥库，登记/marker 指库根时卸载候选照常摆到 DelTree
      确认前连带删全部保存凭据、DPAPI 主密钥与机器密钥，
      加密数据再无恢复路径。精确相等即危险；专用子目录
      （Credentials\JarvisData）照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Credentials') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Credentials') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Protect') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Crypto') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Vault') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Vault') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Crypto') or
    { 证书/CNG密钥库根精确同拒（第一百五十三批 C，同 zip
      PS1 两 Assert 精确根集、NSI JarvisRejectSharedRootExact）：
      152C 拒凭据密钥库根七处，但证书库根
      %APPDATA%\Microsoft\SystemCertificates、
      %LOCALAPPDATA%\Microsoft\SystemCertificates、
      %ProgramData%\Microsoft\SystemCertificates 与 CNG 用户
      密钥根 %LOCALAPPDATA%\Microsoft\Crypto（152C 只覆盖
      Roaming/ProgramData Crypto，漏 Local 变体）本身三面
      零覆盖——选作程序/数据/备份目录，文件散落证书/CNG
      密钥库，登记/marker 指库根时卸载候选照常摆到 DelTree
      确认前连带删用户/机器证书与 CNG 私钥，签名/加密数据
      再无恢复。精确相等即危险；专用子目录
      （SystemCertificates\JarvisData）照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\SystemCertificates') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\SystemCertificates') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\SystemCertificates') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Crypto') or
    { 安装包缓存根精确同拒（第一百五十四批 C，同 zip
      PS1 两 Assert 精确根集、NSI JarvisRejectSharedRootExact）：
      153C 拒证书/CNG 密钥库根，但 Burn/WiX 安装包缓存根
      %ProgramData%\Package Cache（全用户）与
      %LOCALAPPDATA%\Package Cache（per-user）本身三面
      零覆盖——选作程序/数据/备份目录，文件散落缓存整树，
      登记/marker 指缓存根时卸载候选照常摆到 DelTree
      确认前连带删全部 Burn 应用修复/修改/卸载所需的缓存
      安装包，无关应用修复卸载随之断裂。精确相等即危险；
      专用子目录（Package Cache\JarvisData）照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Package Cache') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Package Cache') or
    { 崩溃转储根精确同拒（第一百五十五批 C，同 zip
      PS1 两 Assert 精确根集、NSI JarvisRejectSharedRootExact）：
      154C 拒安装包缓存根，但崩溃转储/错误报告根
      %LOCALAPPDATA%\CrashDumps（per-user 应用崩溃转储）、
      %LOCALAPPDATA%\Microsoft\Windows\WER（per-user
      错误报告）与 %ProgramData%\Microsoft\Windows\WER
      （全用户错误报告）本身三面零覆盖——选作程序/数据/
      备份目录，文件散落进程内存转储与错误报告整树，
      磁盘清理/WER 清理例行处置，登记/marker 指转储根时
      卸载候选照常摆到 DelTree 确认前连带删全部转储与
      报告。精确相等即危险；专用子目录
      （CrashDumps\JarvisData、WER\JarvisData）与普通
      同名目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\CrashDumps') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\WER') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\WER') or
    { 身份令牌缓存根精确同拒（第一百五十六批 C，同 zip
      PS1 两 Assert 精确根集、NSI JarvisRejectSharedRootExact）：
      155C 拒崩溃转储根、152C/153C 拒凭据/证书/CNG 密钥库
      根，但身份令牌缓存根
      %LOCALAPPDATA%\Microsoft\TokenBroker（WAM 令牌代理
      缓存）、%LOCALAPPDATA%\Microsoft\IdentityCache
      （Azure AD 身份缓存）与
      %LOCALAPPDATA%\Microsoft\OneAuth（OneAuth 账号缓存）
      本身三面零覆盖——选作程序/数据/备份目录，文件散落
      登录令牌缓存整树，登记/marker 指缓存根时卸载候选
      照常摆到 DelTree 确认前连带删全部 Microsoft/工作
      账号登录令牌与身份缓存，全应用被迫重新登录、条件
      访问状态丢失。精确相等即危险；专用子目录
      （TokenBroker\JarvisData、OneAuth\JarvisData）与
      普通同名目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\TokenBroker') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\IdentityCache') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\OneAuth') or
    { 全用户系统服务数据根精确同拒（第一百五十七批 C，同 zip
      PS1 两 Assert 精确根集、NSI JarvisRejectSharedRootExact）：
      %ProgramData%\Microsoft\Ngc（Hello PIN 容器）、
      %ProgramData%\Microsoft\Windows Defender（定义/隔离区）
      与 %ProgramData%\Microsoft\Search（搜索索引）本身三面
      零覆盖——卸载递归删连带删 PIN 容器/隔离区/索引。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Ngc') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows Defender') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Search') or
    { Windows更新编排/下载队列根精确同拒（第一百五十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%ProgramData%\USOShared
      （更新编排共享状态）、%ProgramData%\USOPrivate（更新
      存储）与 %ProgramData%\Microsoft\Network\Downloader
      （BITS 传输队列）本身三面零覆盖——卸载递归删连带删
      更新编排状态/已下载更新存储/BITS 队列，Windows 更新
      与后台下载断裂。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\USOShared') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\USOPrivate') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Network\Downloader') or
    { 网络连接配置文件根精确同拒（第一百五十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%ProgramData%\Microsoft\
      Wlansvc（Wi-Fi 配置文件）、\Microsoft\WwanSvc（移动
      宽带配置文件）、\Microsoft\Network\Connections（全
      用户 RAS/VPN 电话簿）与 %APPDATA%\Microsoft\Network\
      Connections（当前用户 RAS/VPN 电话簿）本身三面零
      覆盖——卸载递归删连带删保存的 Wi-Fi/移动宽带配置
      文件与 RAS/VPN 电话簿，网络连接断裂。精确相等即
      危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Wlansvc') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\WwanSvc') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Network\Connections') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Network\Connections') or
    { 系统状态数据库根精确同拒（第一百六十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%ProgramData%\Microsoft\
      Windows\AppRepository（应用部署 StateRepository）、
      \Microsoft\Windows\CapabilityAccessManager（隐私能力
      授权同意数据库）、%LOCALAPPDATA%\Microsoft\Windows\
      CloudStore（shell/设置 CloudStore）与 %LOCALAPPDATA%\
      ConnectedDevicesPlatform（活动历史/CDP 缓存）本身三面
      零覆盖——卸载递归删连带删应用部署状态、能力授权记录、
      shell 设置状态与活动历史，Store/应用部署与隐私授权
      状态断裂。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\AppRepository') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\CapabilityAccessManager') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\CloudStore') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\ConnectedDevicesPlatform') or
    { 系统交付与安全状态根精确同拒（第一百六十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%ProgramData%\Microsoft\
      Windows\DeliveryOptimization（传递优化更新缓存）、
      \Microsoft\Provisioning（配置包）、\Microsoft\
      Diagnosis（诊断数据/DiagTrack ETL 日志）与
      \Microsoft\Windows Security（Windows 安全中心状态）
      本身三面零覆盖——卸载递归删连带删更新交付缓存、
      已应用配置包、诊断数据与安全中心状态，更新交付、
      设备配置与安全状态断裂。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\DeliveryOptimization') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Provisioning') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Diagnosis') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows Security') or
    { 系统策略与设备状态根精确同拒（第一百六十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%ProgramData%\Microsoft\
      Group Policy（已应用组策略缓存）、\Microsoft\Windows\
      Maps（离线地图）、\Microsoft\Windows\
      DeviceMetadataStore（设备元数据包）与 \Microsoft\
      Windows\Hyper-V（Hyper-V 虚拟机配置）本身三面零
      覆盖——卸载递归删连带删已应用策略、离线地图、设备
      元数据与虚拟机配置，策略应用、地图、设备呈现与
      虚拟化断裂。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Group Policy') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\Maps') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\DeviceMetadataStore') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\Hyper-V') or
    { 系统容器与外壳内容根精确同拒（第一百六十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%ProgramData%\Microsoft\
      Windows\Containers（Windows 容器与 Sandbox 基础镜像/
      状态）、\Microsoft\Windows\GameExplorer（游戏资源
      管理器元数据/封面）、\Microsoft\Windows\Ringtones
      （系统铃声）与 \Microsoft\Windows\RetailDemo（零售
      演示内容/状态）本身三面零覆盖——卸载递归删连带删容器
      镜像/状态、游戏元数据、系统铃声与零售演示内容，容器/
      Sandbox、游戏资源管理器、铃声与零售演示状态断裂。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\Containers') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\GameExplorer') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\Ringtones') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Microsoft\Windows\RetailDemo') or
    { 每用户外壳状态根精确同拒（第一百六十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%LOCALAPPDATA%\Microsoft\
      Windows\Fonts（每用户字体）、\Microsoft\Windows\
      Notifications（通知数据库）、\Microsoft\Windows\
      Clipboard（剪贴板历史）与 \Microsoft\Windows\Themes
      （每用户主题）本身三面零覆盖——卸载递归删连带删每用户
      字体、通知历史、剪贴板历史与主题，字体、通知、剪贴板
      与主题状态断裂。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\Fonts') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\Notifications') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\Clipboard') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\Themes') or
    { 每用户外壳库与账户同步根精确同拒（第一百六十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Microsoft\
      Windows\Libraries（库定义）、\Microsoft\Windows\
      AccountPictures（账户头像）、%LOCALAPPDATA%\Microsoft\
      Windows\SettingSync（设置同步状态）与 \Microsoft\
      Windows\Application Shortcuts（应用快捷方式）本身
      三面零覆盖——卸载递归删连带删库定义、账户头像、设置
      同步状态与应用快捷方式，库、头像、同步与快捷方式
      状态断裂。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Windows\Libraries') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Windows\AccountPictures') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\SettingSync') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Windows\Application Shortcuts') or
    { 浏览器配置文件根精确同拒（第一百六十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%LOCALAPPDATA%\Microsoft\
      Edge\User Data（Edge 全部配置文件）、%LOCALAPPDATA%\
      Google\Chrome\User Data（Chrome 全部配置文件）、
      %APPDATA%\Mozilla\Firefox\Profiles（Firefox 漫游
      配置文件）与 %LOCALAPPDATA%\Mozilla\Firefox\Profiles
      （Firefox 本地缓存配置文件）本身三面零覆盖——卸载
      递归删连带删全部浏览器配置文件、保存的密码、历史与
      会话，浏览器状态断裂。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Edge\User Data') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Google\Chrome\User Data') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Mozilla\Firefox\Profiles') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Mozilla\Firefox\Profiles') or
    { 邮件客户端配置文件根精确同拒（第一百六十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Microsoft\
      Outlook（Outlook 漫游配置文件与签名/规则）、
      %LOCALAPPDATA%\Microsoft\Outlook（Outlook 本地
      OST/PST 数据文件）、%APPDATA%\Thunderbird\Profiles
      （Thunderbird 漫游配置文件）与 %LOCALAPPDATA%\
      Thunderbird\Profiles（Thunderbird 本地缓存配置
      文件）本身三面零覆盖——卸载递归删连带删全部邮件
      账户配置、本地邮件数据与地址簿，邮件状态断裂。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Outlook') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Microsoft\Outlook') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Thunderbird\Profiles') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Thunderbird\Profiles') or
    { 即时通讯/协作客户端配置文件根精确同拒（第一百六十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Microsoft\
      Teams（Teams 经典版漫游配置文件与本地缓存）、
      %APPDATA%\Slack（Slack 工作区配置与缓存）、
      %APPDATA%\discord（Discord 账户配置与缓存）与
      %APPDATA%\Zoom（Zoom 会议配置与录制设置）本身三面
      零覆盖——卸载递归删连带删全部协作账户配置、聊天缓存
      与会议设置，协作状态断裂。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Microsoft\Teams') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Slack') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\discord') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Zoom') or
    { 开发工具/IDE 配置文件根精确同拒（第一百六十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Code（VS Code
      用户设置、工作区存储与扩展状态）、%APPDATA%\Cursor
      （Cursor 编辑器配置文件与工作区状态）、
      %APPDATA%\JetBrains（JetBrains IDE 漫游配置）与
      %LOCALAPPDATA%\JetBrains（JetBrains 本地缓存与索引）
      本身三面零覆盖——卸载递归删连带删全部编辑器/IDE
      配置文件、工作区状态与索引，开发环境断裂。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Code') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Cursor') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\JetBrains') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\JetBrains') or
    { 密码管理器保险库根精确同拒（第一百七十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%LOCALAPPDATA%\1Password
      （1Password 本地保险库数据库）、%APPDATA%\1Password
      （1Password 应用设置）、%APPDATA%\Bitwarden
      （Bitwarden data.json 保险库）与
      %APPDATA%\KeePassXC（KeePassXC 配置与最近数据库/
      密钥文件引用）本身三面零覆盖——卸载递归删连带删
      本地保险库与解锁配置，凭据再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\1Password') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\1Password') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Bitwarden') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\KeePassXC') or
    { 开发凭证根精确同拒（第一百七十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.ssh
      （OpenSSH 私钥/config/known_hosts）、
      %APPDATA%\gnupg（GnuPG/Gpg4win 私钥与信任库）、
      %USERPROFILE%\.aws（AWS config/credentials）与
      %USERPROFILE%\.kube（kubeconfig 集群凭证/token）
      本身三面零覆盖——卸载递归删连带删 SSH/GPG 私钥
      与云/集群凭证，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.ssh') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\gnupg') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.aws') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.kube') or
    { 云/容器凭证根精确同拒（第一百七十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.azure
      （Azure CLI 账户配置/MSAL token 缓存/服务主体
      条目）、%APPDATA%\gcloud（Google Cloud CLI
      配置/凭据/ADC）、%USERPROFILE%\.docker（Docker
      config.json 镜像仓库认证与凭据助手设置）与
      %APPDATA%\terraform.d（Terraform
      credentials.tfrc.json HCP/Terraform Enterprise
      token 与插件）本身三面零覆盖——卸载递归删连带
      删云/仓库/基础设施 token，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.azure') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\gcloud') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.docker') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\terraform.d') or
    { 包注册表凭证根精确同拒（第一百七十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\GitHub CLI
      （gh hosts.yml/config.yml 账户与 token 条目）、
      %USERPROFILE%\.cargo（Cargo credentials.toml
      注册表 token 与 bin）、%USERPROFILE%\.m2（Maven
      settings.xml 服务器凭证/settings-security.xml
      主密码/本地仓库）与 %APPDATA%\NuGet
      （NuGet.Config 包源凭证）本身三面零覆盖——卸载
      递归删连带删注册表/GitHub token，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GitHub CLI') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.cargo') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.m2') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\NuGet') or
    { 开发工具链家目录根精确同拒（第一百七十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.gradle
      （Gradle gradle.properties 凭证/签名属性、wrapper
      发行版、缓存与 daemon）、%USERPROFILE%\.nuget
      （NuGet 全局包文件夹 packages/http-cache，与
      %APPDATA%\NuGet 配置根不同）、
      %USERPROFILE%\.rustup（rustup 工具链与
      settings.toml，与 .cargo 不同）与
      %USERPROFILE%\.android（adbkey 私钥、
      debug.keystore 与 AVD）本身三面零覆盖——卸载
      递归删连带删工具链、签名/adb 密钥与凭证属性，
      再无恢复。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.gradle') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.nuget') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.rustup') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.android') or
    { 运行时版本管理根精确同拒（第一百七十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.bun
      （Bun bin 与 install/cache 全局包）、
      %LOCALAPPDATA%\Volta（Volta Windows 家目录：
      tools/image 的 Node/npm/yarn 工具链、bin shims
      与用户默认工具链，与 Unix 的 .volta 不同）、
      %USERPROFILE%\.pyenv（pyenv-win 的
      pyenv-win/versions Python 安装与 bin/shims）与
      %USERPROFILE%\.dotnet（tools 全局工具与用户级
      .NET 状态）本身三面零覆盖——卸载递归删连带删
      运行时、shims 与全局工具，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.bun') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Volta') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.pyenv') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.dotnet') or
    { 包管理器全局家目录根精确同拒（第一百七十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Composer
      （Composer Windows 家目录：auth.json 仓库凭证、
      全局 config 与 vendor/bin）、%APPDATA%\npm
      （npm Windows 全局 prefix：node_modules 全局包
      与命令 shims）、%LOCALAPPDATA%\pnpm
      （PNPM_HOME：pnpm 本体、全局包、shims 与
      store）与 %USERPROFILE%\.gem（RubyGems
      credentials API key 与用户 gems）本身三面
      零覆盖——卸载递归删连带删全局包、shims 与
      注册表凭证，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Composer') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\npm') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\pnpm') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.gem') or
    { AI助手与本地模型家目录根精确同拒（第一百七十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.claude
      （Claude Code 家目录：settings、会话历史、
      skills/plugins 与登录状态）、%USERPROFILE%\.codex
      （Codex 家目录：config.toml、auth.json 凭证、
      history 与 logs）、%USERPROFILE%\.cursor
      （Cursor 用户家目录：扩展与 MCP 配置）与
      %USERPROFILE%\.ollama（Ollama 家目录：已下载
      本地模型 blobs 与 manifests）本身三面零覆盖——
      卸载递归删连带删登录状态、会话历史、扩展与
      数 GB 已下载模型，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.claude') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.codex') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.cursor') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.ollama') or
    { 编辑器扩展家目录根精确同拒（第一百七十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.vscode
      （VS Code 用户家目录：已装扩展）、
      %USERPROFILE%\.windsurf（Windsurf 用户家目录：
      扩展）、%USERPROFILE%\.trae（Trae 用户家目录：
      扩展）与 %USERPROFILE%\.eclipse（Eclipse 用户
      家目录：p2 pool 与 plugins）本身三面零覆盖——
      卸载递归删连带删全部已装扩展与插件，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.vscode') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.windsurf') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.trae') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.eclipse') or
    { 跨平台工具家目录根精确同拒（第一百七十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.config
      （多款跨平台 CLI/终端工具的配置根）、
      %USERPROFILE%\.local（本地数据/状态/bin 根）、
      %USERPROFILE%\.cache（跨平台工具缓存根）与
      %USERPROFILE%\.deno（Deno 家目录：bin 与模块
      缓存）本身三面零覆盖——卸载递归删连带删全部
      跨平台工具配置、本地数据、缓存与 Deno
      运行时/模块缓存，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.config') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.local') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.cache') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.deno') or
    { 基础设施工具家目录根精确同拒（第一百八十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.minikube
      （本地 Kubernetes 集群/证书/配置）、
      %USERPROFILE%\.vagrant.d（Vagrant boxes/密钥/
      机器状态）、%USERPROFILE%\.ansible（Ansible
      roles/collections/配置）与
      %USERPROFILE%\.terraform.d（Terraform 插件缓存
      与凭证文件）本身三面零覆盖——卸载递归删连带删
      本地集群、虚拟机镜像与状态、自动化资产、插件
      缓存与凭证，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.minikube') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.vagrant.d') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.ansible') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.terraform.d') or
    { 部署平台工具家目录根精确同拒（第一百八十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.pulumi
      （Pulumi 凭证/stack 状态/插件）、
      %USERPROFILE%\.fly（Fly.io CLI 配置与登录态）、
      %USERPROFILE%\.wrangler（Cloudflare Wrangler
      配置/登录态/缓存）与 %USERPROFILE%\.supabase
      （Supabase CLI 配置与访问令牌）本身三面零覆盖
      ——卸载递归删连带删部署凭证、stack 状态、平台
      配置与缓存，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.pulumi') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.fly') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.wrangler') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.supabase') or
    { 云厂商 CLI 凭证根精确同拒（第一百八十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.oci
      （Oracle Cloud CLI 配置与 API 签名私钥）、
      %USERPROFILE%\.aliyun（Alibaba Cloud CLI
      config.json AccessKey）、%USERPROFILE%\.tccli
      （Tencent Cloud CLI default.credential
      SecretId/SecretKey）与 %USERPROFILE%\.hcloud
      （Huawei Cloud KooCLI config.json 加密 AK/SK）
      本身三面零覆盖——卸载递归删连带删云厂商凭证
      与 CLI 配置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.oci') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.aliyun') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.tccli') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.hcloud') or
    { AI 编程助手家目录根精确同拒（第一百八十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\.gemini
      （Gemini CLI settings.json、oauth_creds.json 与
      .env API Key）、%USERPROFILE%\.continue
      （Continue config.yaml 与 .env secrets）、
      %USERPROFILE%\.codeium（Codeium / Windsurf
      windsurf\mcp_config.json 与登录状态）与
      %USERPROFILE%\.augment（Augment Auggie CLI
      settings.json 与 session.json 登录会话）本身
      三面零覆盖——卸载递归删连带删 AI 助手凭证与
      配置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.gemini') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.continue') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.codeium') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.augment') or
    { 同步与远程接入配置根精确同拒（第一百八十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%USERPROFILE%\OpenVPN
      （OpenVPN GUI 每用户 config\*.ovpn 与证书/密钥）、
      %LOCALAPPDATA%\Syncthing（config.xml 与
      cert.pem/key.pem 设备身份）、%APPDATA%\rclone
      （rclone.conf 云存储令牌/密码）与 %APPDATA%\kopia
      （repository.config 备份仓库连接配置）本身
      三面零覆盖——卸载递归删连带删 VPN、同步、
      云存储与备份凭证与配置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\OpenVPN') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Syncthing') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\rclone') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\kopia') or
    { 笔记与学习数据根精确同拒（第一百八十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\obsidian
      （Obsidian 全局设置与 vault 清单 obsidian.json）、
      %USERPROFILE%\.config\joplin-desktop（Joplin
      profile，database.sqlite 全部笔记与 resources
      附件）、%USERPROFILE%\.logseq（Logseq 插件与
      设置）与 %APPDATA%\Anki2（Anki collection
      牌组、媒体与备份）本身三面零覆盖——卸载递归删
      连带删笔记、学习牌组与应用配置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\obsidian') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.config\joplin-desktop') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.logseq') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Anki2') or
    { 设计与创作工具数据根精确同拒（第一百八十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\GIMP
      （GIMP 各版本配置、笔刷、脚本与插件）、
      %APPDATA%\inkscape（Inkscape 偏好、扩展与
      模板）、%APPDATA%\krita（Krita 资源库：笔刷、
      预设与 resourcecache.sqlite）与
      %APPDATA%\Blender Foundation（Blender 各版本
      配置、脚本、预设与 startup/userpref blend
      文件）本身三面零覆盖——卸载递归删连带删创作
      工具配置、笔刷、预设与扩展，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GIMP') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\inkscape') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\krita') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Blender Foundation') or
    { 音视频工具数据根精确同拒（第一百八十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\audacity
      （Audacity audacity.cfg、pluginregistry/
      pluginsettings 与 Plug-Ins）、
      %APPDATA%\obs-studio（OBS Studio 配置档、
      场景集合、plugin_config 与日志）、
      %APPDATA%\HandBrake（HandBrake 配置数据与
      自定义预设）与 %APPDATA%\vlc（VLC vlcrc
      偏好、热键与 vlc-qt-interface.ini）本身三面
      零覆盖——卸载递归删连带删音视频工具配置、
      配置档、场景、预设与插件，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\audacity') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\obs-studio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\HandBrake') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\vlc') or
    { 文档与阅读工具数据根精确同拒（第一百八十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\LibreOffice
      （LibreOffice 4\user 配置档：扩展、自定义词典
      与模板）、%APPDATA%\Adobe（Adobe 各产品偏好与
      Acrobat DC 自定义图章）、%LOCALAPPDATA%\SumatraPDF
      （SumatraPDF-settings.txt 设置与缩略图缓存，亦为
      每用户默认安装目录）与 %APPDATA%\Zotero
      （Zotero\Profiles 配置档偏好与扩展）本身三面
      零覆盖——卸载递归删连带删文档与阅读工具配置档、
      偏好、图章与扩展，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\LibreOffice') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Adobe') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\SumatraPDF') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Zotero') or
    { 笔记与写作工具数据根精确同拒（第一百八十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Notion
      （Notion 桌面版会话、离线缓存与偏好）、
      %APPDATA%\Evernote（Evernote 本地笔记数据库）、
      %APPDATA%\Typora（Typora settings.toml 设置、
      themes 主题、templates 模板与 snippets）与
      %APPDATA%\calibre（calibre 配置目录：
      customize.py.json、gui.json 与 plugins 插件）
      本身三面零覆盖——卸载递归删连带删笔记与写作
      工具本地数据库、会话、设置、主题、模板与
      插件，再无恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Notion') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Evernote') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Typora') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\calibre') or
    { 通讯与媒体工具数据根精确同拒（第一百九十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Telegram Desktop
      （Telegram Desktop tdata 会话、缓存与设置）、
      %APPDATA%\Signal（Signal 本地消息数据库、附件
      与配置）、%APPDATA%\Element（Element 会话、
      加密存储与偏好）与 %APPDATA%\Spotify
      （Spotify prefs、缓存与本地状态）本身三面
      零覆盖——卸载递归删连带删通讯与媒体工具会话、
      本地数据库、附件、设置与缓存，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Telegram Desktop') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Signal') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Element') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Spotify') or
    { 下载客户端数据根精确同拒（第一百九十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\qBittorrent
      （qBittorrent.ini 设置与 RSS）、
      %APPDATA%\uTorrent（settings.dat、resume.dat、
      dht.dat、rss.dat 与已载 .torrent 文件）、
      %APPDATA%\BitTorrent（settings.dat、resume.dat、
      dht.dat 与 rss.dat）与 %APPDATA%\deluge
      （core.conf、auth、state 内 .torrent 文件与
      plugins）本身三面零覆盖——卸载递归删连带删下载
      客户端设置、续传状态、种子元数据与插件，再无
      恢复。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\qBittorrent') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\uTorrent') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\BitTorrent') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\deluge') or
    { 媒体播放器数据根精确同拒（第一百九十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\foobar2000
      （配置、播放列表与媒体库）、%APPDATA%\Kodi
      （userdata 设置、插件与数据库）、
      %APPDATA%\mpv（mpv.conf 与续播记录）与
      %APPDATA%\AIMP（设置与播放列表）本身三面零
      覆盖——卸载递归删连带删媒体播放器设置、播放
      列表、媒体库数据与续播状态，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\foobar2000') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Kodi') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\mpv') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\AIMP') or
    { 文件管理器数据根精确同拒（第一百九十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\GHISLER
      （Total Commander 配置与插件设置）、%APPDATA%\XYplorer
      （配置、目录与会话状态）、
      %APPDATA%\doublecmd（Double Commander 配置与历史）与
      %APPDATA%\GPSoftware（Directory Opus 配置树）本身三面零
      覆盖——卸载递归删连带删文件管理器设置、目录、
      历史与会话状态，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GHISLER') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\XYplorer') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\doublecmd') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GPSoftware') or
    { 压缩工具数据根精确同拒（第一百九十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\WinRAR
      （配置、主题与注册密钥）、%APPDATA%\PeaZip
      （配置与书签）、
      %APPDATA%\Bandizip（配置与历史）与
      %APPDATA%\IZArc（配置与收藏）本身三面零
      覆盖——卸载递归删连带删压缩工具设置、书签、
      历史与注册数据，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\WinRAR') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PeaZip') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Bandizip') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\IZArc') or
    { 桌面效率工具数据根精确同拒（第一百九十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Everything
      （搜索索引与配置）、%APPDATA%\Listary
      （启动器配置与历史）、
      %APPDATA%\Ditto（剪贴板历史数据库）与
      %APPDATA%\Greenshot（截图配置与历史）本身三面零
      覆盖——卸载递归删连带删搜索索引、启动器与截图
      历史及剪贴板历史数据库，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Everything') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Listary') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Ditto') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Greenshot') or
    { 远程连接工具数据根精确同拒（第一百九十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\FileZilla
      （站点管理器条目、最近服务器与设置）、
      %APPDATA%\Cyberduck（书签、历史与连接配置）、
      %APPDATA%\mRemoteNG（连接树 confCons.xml 与已存
      凭据）与 %APPDATA%\Termius（主机、密钥、身份与
      片段库）本身三面零覆盖——卸载递归删连带删已存
      站点、书签、连接树与主机密钥库，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\FileZilla') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Cyberduck') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\mRemoteNG') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Termius') or
    { 切片工具数据根精确同拒（第一百九十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\PrusaSlicer
      （打印机、耗材与打印预设及快照）、
      %APPDATA%\BambuStudio（用户预设与
      BambuStudio.conf）、%APPDATA%\OrcaSlicer（用户
      预设与 OrcaSlicer.conf）与 %APPDATA%\cura
      （UltiMaker Cura 按版本配置、材料与质量预设）
      本身三面零覆盖——卸载递归删连带删调校好的
      打印机、耗材与工艺预设，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PrusaSlicer') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\BambuStudio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\OrcaSlicer') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\cura') or
    { 音频制作工具数据根精确同拒（第一百九十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\REAPER
      （配置、FX 链、键位与模板）、
      %APPDATA%\Ableton（Live 各版本偏好、模板与
      撤销历史）、%APPDATA%\Steinberg（Cubase 等
      程序设置与预设）与 %APPDATA%\PreSonus
      （Studio One 各版本设置与许可）本身三面
      零覆盖——卸载递归删连带删调校好的音频/MIDI
      设置、预设与模板，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\REAPER') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Ableton') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Steinberg') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PreSonus') or
    { 工程设计工具数据根精确同拒（第一百九十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\FreeCAD
      （user.cfg/system.cfg、宏与工作台）、
      %APPDATA%\QGIS（QGIS3 用户配置档、插件、模板
      与处理模型）、%APPDATA%\SketchUp（各版本模板、
      材质、样式、组件与插件）与 %APPDATA%\kicad
      （各版本设置与全局符号/封装库表）本身三面
      零覆盖——卸载递归删连带删调校好的设计设置、
      配置档、模板与库表，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\FreeCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\QGIS') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SketchUp') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\kicad') or
    { 数据库工具数据根精确同拒（第二百批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\DBeaverData
      （DBeaver 工作区：项目连接配置、脚本、图与
      驱动）、%APPDATA%\pgAdmin（pgadmin4.db 服务器
      登记/设置与日志）、%APPDATA%\MongoDB Compass
      （收藏连接、查询历史与保存聚合）与
      %APPDATA%\HeidiSQL（tabs.ini 标签恢复、Backups
      与 Sessionlogs）本身三面零覆盖——卸载递归删
      连带删数据库连接配置、脚本与查询历史，再无
      恢复。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\DBeaverData') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\pgAdmin') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\MongoDB Compass') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\HeidiSQL') or
    { API 测试工具数据根精确同拒（第二百零一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Postman
      （集合、工作区与请求历史）、%APPDATA%\Insomnia
      （工作区、请求集合与环境配置）、
      %APPDATA%\Apifox（项目、接口集合与环境配置）与
      %APPDATA%\Bruno（集合偏好、请求历史与环境配置）
      本身三面零覆盖——卸载递归删连带删接口集合、
      环境配置与请求历史，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Postman') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Insomnia') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Apifox') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Bruno') or
    { 文本编辑器工具数据根精确同拒（第二百零二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Notepad++
      （配置、插件与未保存会话备份）、
      %APPDATA%\Sublime Text（设置、包与会话状态）、
      %APPDATA%\Atom（配置、包与项目状态）与
      %APPDATA%\Brackets（扩展、偏好与项目状态）
      本身三面零覆盖——卸载递归删连带删编辑器配置、
      插件扩展与未保存会话备份，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Notepad++') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Sublime Text') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Atom') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Brackets') or
    { 远程桌面工具数据根精确同拒（第二百零三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\AnyDesk
      （身份、地址簿与会话设置）、
      %APPDATA%\TeamViewer（伙伴列表、连接日志与设置）、
      %APPDATA%\RustDesk（配置、地址簿与会话状态）与
      %APPDATA%\Splashtop（账号/设备与连接设置）
      本身三面零覆盖——卸载递归删连带删远程身份、
      地址簿与会话设置，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\AnyDesk') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\TeamViewer') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\RustDesk') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Splashtop') or
    { 密码保险库数据根精确同拒（第二百零四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\LastPass
      （保险库缓存、账号与会话状态）、
      %APPDATA%\Dashlane（保险库数据、设备注册与设置）、
      %APPDATA%\NordPass（保险库数据与账号设置）与
      %APPDATA%\RoboForm（密码卡、身份与设置）
      本身三面零覆盖——卸载递归删连带删保险库缓存、
      账号状态与设置，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\LastPass') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Dashlane') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\NordPass') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\RoboForm') or
    { 加密货币钱包数据根精确同拒（第二百零五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：%APPDATA%\Exodus
      （加密钱包、资产与账号状态）、
      %APPDATA%\Electrum（钱包文件、密钥与设置）、
      %APPDATA%\Ledger Live（账户、设备与设置）与
      %APPDATA%\Sparrow（钱包、密钥库与设置）
      本身三面零覆盖——卸载递归删连带删钱包文件、
      密钥与账户状态，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Exodus') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Electrum') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Ledger Live') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Sparrow') or
    { VPN客户端数据根精确同拒（第二百零六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Mullvad VPN（守护进程设置与
      gui_settings.json）、%LOCALAPPDATA%\NordVPN
      （应用缓存、账号与设置状态）、
      %LOCALAPPDATA%\ProtonVPN（应用日志、会话与
      设置）与 %LOCALAPPDATA%\ExpressVPN（应用
      日志、账号与设置状态）本身三面零覆盖——
      卸载递归删连带删 VPN 账号、会话与设置
      状态，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Mullvad VPN') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\NordVPN') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\ProtonVPN') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\ExpressVPN') or
    { 云同步客户端数据根精确同拒（第二百零七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Dropbox（info.json 账号/host
      与同步实例状态）、%LOCALAPPDATA%\Google\DriveFS
      （账号缓存、离线文件与 lost_and_found）、
      %LOCALAPPDATA%\Box\Box（data 同步库、cache
      离线缓存与 logs）与
      %LOCALAPPDATA%\Mega Limited\MEGAsync（同步
      状态库与加密配置）本身三面零覆盖——卸载
      递归删连带删同步账号、实例与离线文件
      状态，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Dropbox') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Google\DriveFS') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Box\Box') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Mega Limited\MEGAsync') or
    { 备份客户端数据根精确同拒（第二百零八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %ProgramData%\Backblaze（bzdata 设置、文件
      清单与恢复状态）、%ProgramData%\Acronis
      （各服务日志、镜像与 InstallationCache）、
      %ProgramData%\Veeam（Endpoint 作业配置、
      日志与 CBT 状态）与 %ProgramData%\CrashPlan
      （.identity 身份文件、cache 文件/版本清单
      与日志）本身三面零覆盖——卸载递归删连带
      删备份作业、身份、目录清单与恢复状态，
      再无恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Backblaze') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Acronis') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Veeam') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\CrashPlan') or
    { 端点安全客户端数据根精确同拒（第二百零九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %ProgramData%\Malwarebytes（MBAMService 与
      MBAMInstallerService 全局应用数据）、
      %ProgramData%\Kaspersky Lab（trace/dump、
      报告与 QB 隔离备份）、%ProgramData%\Sophos
      （Endpoint Defense 取证快照与 AutoUpdate
      仓库）与 %ProgramData%\AVAST Software
      （Avast 扫描报告与日志）本身三面零覆盖——
      卸载递归删连带删防护状态、隔离、报告与
      更新数据，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Malwarebytes') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Kaspersky Lab') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Sophos') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\AVAST Software') or
    { 游戏存档与世界数据根精确同拒（第二百一十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\.minecraft（Minecraft 世界存档、
      资源包与截图）、%APPDATA%\Factorio（存档、
      模组与配置）、%APPDATA%\StardewValley
      （农场存档）与 %APPDATA%\Ryujinx（模拟器
      存档、固件密钥与配置）本身三面零覆盖——
      卸载递归删连带删世界、存档与模组，再无
      恢复。精确相等即危险；专用子目录照常
      放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\.minecraft') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Factorio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\StardewValley') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Ryujinx') or
    { 财务记账客户端数据根精确同拒（第二百一十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\GnuCash（用户数据、已存报表与
      配置）、%APPDATA%\Quicken（应用数据）、
      %ProgramData%\Intuit（QuickBooks 版本与
      公司文件目录）与 %ProgramData%\Sage
      （Sage 50 Accounts 数据）本身三面零覆盖——
      卸载递归删连带删账本、公司文件与记账
      状态，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GnuCash') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Quicken') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Intuit') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Sage') or
    { 图片查看与管理工具数据根精确同拒（第二百一十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\IrfanView（i_view32.ini 设置与
      最近文件）、%APPDATA%\XnViewMP（xnview.ini
      设置、快捷键与目录数据库）、
      %APPDATA%\FastStone（FSIV 设置与历史
      数据库）与 %APPDATA%\digikam（内部配置
      与下载模型）本身三面零覆盖——卸载递归删
      连带删查看器设置、目录与历史数据库，
      再无恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\IrfanView') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\XnViewMP') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\FastStone') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\digikam') or
    { 虚拟化与模拟器数据根精确同拒（第二百一十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %USERPROFILE%\.VirtualBox（VirtualBox.xml
      全局设置与已注册虚拟机清单）、
      %APPDATA%\VMware（preferences.ini 偏好与
      清单）、%ProgramData%\BlueStacks_nxt
      （Engine 实例 Data.vhdx 与
      bluestacks.conf）与
      %LOCALAPPDATA%\Genymobile（Genymotion
      用户目录虚拟设备与日志）本身三面零覆盖——
      卸载递归删连带删虚拟机与模拟器注册、偏好
      与实例磁盘，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.VirtualBox') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\VMware') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\BlueStacks_nxt') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Genymobile') or
    { 截图工具数据根精确同拒（第二百一十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\ShareX（ApplicationConfig 与
      HotkeysConfig 设置与截图历史）、
      %APPDATA%\flameshot（flameshot.ini 配置）、
      %LOCALAPPDATA%\TechSmith（Snagit 用户设置
      与 DataStore 自动保存捕获）与
      %APPDATA%\PicPick（picpick.ini 设置）本身
      三面零覆盖——卸载递归删连带删截图设置、历史
      与自动保存捕获，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\ShareX') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\flameshot') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\TechSmith') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PicPick') or
    { PDF 阅读与编辑工具数据根精确同拒（第二百一十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Foxit Software（Foxit PDF
      Reader/Editor 预定义文本与设置）、
      %APPDATA%\PDF-XChange（用户数据、印章与
      脚本）、%APPDATA%\Nitro（Nitro PDF
      Creator 数据）与 %LOCALAPPDATA%\PDF24
      （Toolbox WebView2 用户数据与崩溃转储）本身
      三面零覆盖——卸载递归删连带删 PDF 工具设置、
      印章、脚本与 Toolbox 数据，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Foxit Software') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PDF-XChange') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Nitro') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\PDF24') or
    { 游戏启动器数据根精确同拒（第二百一十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\EpicGamesLauncher（Epic Games
      Launcher 的 Saved 配置、日志与 webcache）、
      %LOCALAPPDATA%\Battle.net（Battle.net 应用
      本地数据与缓存）、%LOCALAPPDATA%\Ubisoft
      Game Launcher（Ubisoft Connect 缓存、设置与
      日志）与 %LOCALAPPDATA%\GOG.com（GOG Galaxy
      的 storage、设置、数据库与 webcache）本身
      三面零覆盖——卸载递归删连带删启动器设置、库
      状态与本地数据，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\EpicGamesLauncher') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Battle.net') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Ubisoft Game Launcher') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\GOG.com') or
    { 科教创作工具数据根精确同拒（第二百一十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\OpenSCAD（用户配置与模板、
      配色）、%LOCALAPPDATA%\MuseScore（MuseScore4
      工作区、扩展与本地乐谱副本）、
      %APPDATA%\Stellarium（config.ini 与用户数据、
      脚本）与 %APPDATA%\GeoGebra（Classic 6
      设置）本身三面零覆盖——卸载递归删连带删工具
      设置、工作区与用户数据，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\OpenSCAD') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\MuseScore') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Stellarium') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GeoGebra') or
    { 视频剪辑工具数据根精确同拒（第二百一十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\kdenlive（素材库与特效模板）、
      %APPDATA%\LosslessCut（设置、快捷键、日志与
      缓存）、%LOCALAPPDATA%\CapCut（User Data 草稿
      项目与缓存）与 %LOCALAPPDATA%\Meltytech
      （Shotcut 日志、缓存与预设）本身三面零覆盖——
      卸载递归删连带删编辑器设置、素材库、预设与
      草稿项目，再无恢复。精确相等即危险；专用子
      目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\kdenlive') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\LosslessCut') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\CapCut') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Meltytech') or
    { RAW 照片编辑工具数据根精确同拒（第二百一十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\darktable（配置与图库数据库）、
      %LOCALAPPDATA%\RawTherapee（设置与自定义处理
      配置文件）、%LOCALAPPDATA%\CaptureOne（预设、
      工作区与目录备份）与 %LOCALAPPDATA%\DxO
      （PhotoLab 预设、光学模块与用户配置）本身三面
      零覆盖——卸载递归删连带删编辑器配置、图库
      数据库、预设与备份，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\darktable') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\RawTherapee') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\CaptureOne') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\DxO') or
    { 思维导图与图表工具数据根精确同拒（第二百二十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\draw.io（桌面版用户数据：config.json、
      编辑器配置与设置、Local Storage、插件与备份）、
      %APPDATA%\Freeplane（按版本用户目录：
      auto.properties 设置与快捷键、脚本与日志）、
      %APPDATA%\yWorks\yEd（settings.xml、
      realizers.xml 与用户调色板）与
      %LOCALAPPDATA%\TheBrain（MetaDB 元数据库、偏好
      与日志）本身三面零覆盖——卸载递归删连带删图表与
      思维导图工具设置、脚本、调色板与元数据库，再无
      恢复。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\draw.io') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Freeplane') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\yWorks\yEd') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\TheBrain') or
    { 翻译工具数据根精确同拒（第二百二十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\OmegaT（配置目录：omegat.prefs 偏好、
      filters.xml、脚本与插件）、%APPDATA%\MemoQ
      （偏好、停靠布局、忽略列表与 Log 日志）、
      %APPDATA%\Trados（Trados Studio 用户设置、用户
      配置文件与插件）与 %APPDATA%\Virtaal（设置、
      tm.db 翻译记忆库与未保存恢复副本）本身三面零
      覆盖——卸载递归删连带删翻译工具设置、翻译记忆、
      配置文件与插件，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\OmegaT') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\MemoQ') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Trados') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Virtaal') or
    { 家谱工具数据根精确同拒（第二百二十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\RootsMagic（RootsMagicUser.xml 程序
      设置、文件夹设置与最近列表）、%APPDATA%\Calico Pie
      （Family Historian 设置）、%APPDATA%\Incline
      Software（Ancestral Quest ancquest.ini 设置）与
      %LOCALAPPDATA%\gramps（Gramps 用户目录：
      gramps.ini 偏好、grampsdb 家谱数据库与插件）本身
      三面零覆盖——卸载递归删连带删家谱工具设置、数据
      库与插件，再无恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\RootsMagic') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Calico Pie') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Incline Software') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\gramps') or
    { 文献管理工具数据根精确同拒（第二百二十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\EndNote（EndNote 偏好、Searches 保存
      检索与 Logs）、%APPDATA%\Swiss Academic
      Software（Citavi StartupSettings 用户数据目录
      指针）、%LOCALAPPDATA%\Mendeley Ltd（Mendeley
      Desktop 文库数据库与 Downloaded PDF）与
      %LOCALAPPDATA%\org.jabref（JabRef 备份、Lucene
      全文索引与 ssl 存储）本身三面零覆盖——卸载递归
      删连带删文献管理工具设置、文库与备份，再无
      恢复。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\EndNote') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Swiss Academic Software') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Mendeley Ltd') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\org.jabref') or
    { 任务项目管理工具数据根精确同拒（第二百二十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Todoist（Todoist 桌面应用数据与
      离线缓存）、%APPDATA%\Asana（Asana 桌面
      配置文件与缓存）、%APPDATA%\ClickUp（ClickUp
      桌面 Preferences、剪贴板历史与缓存）与
      %APPDATA%\Linear（Linear 桌面 Cache、Code
      Cache 与 GPUCache）本身三面零覆盖——卸载递归
      删连带删任务项目管理工具设置、离线数据与
      缓存，再无恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Todoist') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Asana') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ClickUp') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Linear') or
    { 音乐流媒体客户端数据根精确同拒（第二百二十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\TIDAL（TIDAL 桌面设置与 Cache）、
      %APPDATA%\deezer-desktop（Deezer 桌面离线
      下载 Cache）、%LOCALAPPDATA%\Qobuz（Qobuz
      桌面程序与数据）与 %LOCALAPPDATA%\Amazon
      Music（Amazon Music 本地 Data 缓存）本身三面
      零覆盖——卸载递归删连带删音乐流媒体客户端
      设置、离线数据与缓存，再无恢复。精确相等即
      危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\TIDAL') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\deezer-desktop') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Qobuz') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Amazon Music') or
    { 字幕编辑与转写工具数据根精确同拒（第二百二十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Subtitle Edit（Subtitle Edit
      安装版数据文件夹、设置与下载组件）、
      %APPDATA%\Aegisub（Aegisub 用户配置、自动
      备份与 automation 脚本）、%APPDATA%\Gaupol
      （Gaupol Windows 配置档目录）与
      %LOCALAPPDATA%\Buzz（Buzz 转写模型缓存）
      本身三面零覆盖——卸载递归删连带删字幕编辑
      与转写工具设置、备份、脚本与模型缓存，再无
      恢复。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Subtitle Edit') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Aegisub') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Gaupol') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Buzz') or
    { 音乐库管理与标签工具数据根精确同拒（第二百二十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\MusicBee（MusicBee 设置、库偏好
      与插件）、%APPDATA%\Mp3tag（Mp3tag 标准
      安装配置文件夹）、%APPDATA%\MusicBrainz
      （Picard.ini 设置）与
      %LOCALAPPDATA%\Strawberry（Strawberry
      收藏封面与库数据）本身三面零覆盖——卸载递归
      删连带删音乐库管理与标签工具设置、库数据、
      插件与封面，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\MusicBee') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Mp3tag') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\MusicBrainz') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Strawberry') or
    { RSS订阅阅读器数据根精确同拒（第二百二十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Fluent Reader（Fluent Reader
      订阅与阅读状态）、%LOCALAPPDATA%\RSS Guard 5
      （RSS Guard 用户数据、配置与数据库）、
      %LOCALAPPDATA%\QuiteRss（QuiteRSS feeds.db
      订阅数据库）与 %LOCALAPPDATA%\FeedDemon
      （FeedDemon 订阅与 Watches 数据）本身三面
      零覆盖——卸载递归删连带删 RSS 订阅阅读器
      订阅、阅读状态、配置与数据库，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Fluent Reader') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\RSS Guard 5') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\QuiteRss') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\FeedDemon') or
    { 终端模拟器数据根精确同拒（第二百二十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\alacritty（Alacritty alacritty.toml
      配置）、%APPDATA%\Tabby（Tabby config.yaml
      配置档与设置）、%APPDATA%\Hyper（Hyper
      .hyper.js 配置与插件）与 %APPDATA%\electerm
      （electerm 已存连接、设置与数据库）本身三面
      零覆盖——卸载递归删连带删终端模拟器配置、
      配置档、插件、已存连接与数据库，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\alacritty') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Tabby') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Hyper') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\electerm') or
    { DJ软件数据根精确同拒（第二百三十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\VirtualDJ（VirtualDJ
      database.xml 数据库、设置、播放列表与历史）、
      %LOCALAPPDATA%\Serato（Serato 曲库数据库、
      历史与偏好）、%LOCALAPPDATA%\Native
      Instruments\Traktor（Traktor 流媒体与分析
      数据）与 %APPDATA%\Pioneer\rekordbox6
      （rekordbox 曲库数据库、cue 点与播放列表）
      本身三面零覆盖——卸载递归删连带删 DJ 曲库
      数据库、播放列表、cue 点、历史与设置，
      再无恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\VirtualDJ') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Serato') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Native Instruments\Traktor') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Pioneer\rekordbox6') or
    { 外设配置软件数据根精确同拒（第二百三十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\LGHUB（Logitech G HUB
      settings.db 设备配置与设置）、
      %LOCALAPPDATA%\Razer（Razer Synapse 本地
      设备数据）、%APPDATA%\Corsair（CORSAIR
      iCUE 配置文件与 CUE Backup）与
      %APPDATA%\Elgato\StreamDeck（Stream Deck
      配置文件与配置备份）本身三面零覆盖——
      卸载递归删连带删外设配置、宏、灯效与
      设置，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\LGHUB') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Razer') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Corsair') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Elgato\StreamDeck') or
    { 字体管理工具数据根精确同拒（第二百三十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\FontBase（FontBase 收藏、标签
      与设置）、%LOCALAPPDATA%\Extensis\
      Connect Fonts（Connect Fonts 字体库）、
      %LOCALAPPDATA%\Extensis\Suitcase Fusion
      （Suitcase Fusion 字体库）与 %APPDATA%\
      Proxima Software\FontExpert（FontExpert
      已知字体数据库与库数据）本身三面零覆盖——
      卸载递归删连带删字体收藏、字体库、标签与
      设置，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\FontBase') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Extensis\Connect Fonts') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Extensis\Suitcase Fusion') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Proxima Software\FontExpert') or
    { 家庭媒体服务器数据根精确同拒（第二百三十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Plex Media Server（Plex
      媒体库数据库、元数据与设置）、%APPDATA%\
      Emby-Server（Emby Server 配置、用户、数据库、
      插件与元数据）、%ProgramData%\Jellyfin\Server
      （Jellyfin 媒体库数据库、配置与日志）与
      %ProgramData%\UMS（Universal Media Server
      配置档与媒体数据库）本身三面零覆盖——卸载
      递归删连带删媒体库数据库、元数据、用户与
      服务器设置，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Plex Media Server') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Emby-Server') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Jellyfin\Server') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\UMS') or
    { 业余无线电工具数据根精确同拒（第二百三十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\WSJT-X（WSJT-X 日志与可写
      文件）、%USERPROFILE%\fldigi.files（fldigi
      配置、宏与日志）、%APPDATA%\Log4OM2
      （Log4OM 配置与数据结构）与 %APPDATA%\
      GridTracker2（GridTracker2 设置、备份日志与
      呼号数据库）本身三面零覆盖——卸载递归删连带
      删电台日志、配置、宏与设置，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\WSJT-X') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\fldigi.files') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Log4OM2') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GridTracker2') or
    { 天文摄影工具数据根精确同拒（第二百三十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\NINA（N.I.N.A. 配置档、插件
      与日志）、%LOCALAPPDATA%\siril（Siril 配置与
      标注星表）、%APPDATA%\SharpCap（拍摄配置档
      与传感器分析数据）与 %LOCALAPPDATA%\PHD2
      （暗场库、坏点图与日志）本身三面零覆盖——
      卸载递归删连带删配置档、配置、星表与校准
      数据，再无恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\NINA') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\siril') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SharpCap') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\PHD2') or
    { 标签打印工具数据根精确同拒（第二百三十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\DYMO（DYMO Connect 设置与
      重置文件夹）、%PROGRAMDATA%\NiceLabel
      （NiceLabel 系统文件夹与 product.config）、
      %PROGRAMDATA%\Zebra Technologies
      （ZebraDesigner 3 系统数据）与
      %PROGRAMDATA%\Brady Corp（Brady Workstation
      AddinsData、日志与 GHS 数据库）本身三面零
      覆盖——卸载递归删连带删设置、系统配置、
      插件数据与数据库，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\DYMO') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\NiceLabel') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Zebra Technologies') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Brady Corp') or
    { 激光雕刻与CNC加工工具数据根精确同拒（第二百三十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\LightBurn（LightBurn 偏好与
      设备配置档）、%APPDATA%\xTool Creative Space
      （XCS 缓存与 Local Storage）、
      %PROGRAMDATA%\Vectric（VCarve 应用数据、刀具
      数据库与后处理器）与 %APPDATA%\gSender
      （gSender 配置与日志）本身三面零覆盖——卸载
      递归删连带删偏好、设备配置档、刀具数据库、
      后处理器与机器配置，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\LightBurn') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\xTool Creative Space') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Vectric') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\gSender') or
    { 无人机地面站与飞控配置工具数据根精确同拒（第二百三十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\org.qgroundcontrol（QGroundControl.ini
      设置）、%PROGRAMDATA%\Mission Planner（跨用户
      地图/高程缓存与参数缓存）、
      %LOCALAPPDATA%\betaflight-configurator（NW.js
      User Data 配置）与 %APPDATA%\DJI Assistant 2
      （升级日志）本身三面零覆盖——卸载递归删连带删
      地面站设置、缓存与日志，再无恢复。精确相等即
      危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\org.qgroundcontrol') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Mission Planner') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\betaflight-configurator') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\DJI Assistant 2') or
    { 骑行训练与运动数据分析工具数据根精确同拒（第二百三十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Zwift（Activities/Logs/Workouts）、
      %APPDATA%\TrainerRoad（本地应用数据）、
      %APPDATA%\goldencheetah.org（GoldenCheetah.ini
      系统设置）与 %LOCALAPPDATA%\MyWhoosh（活动 FIT
      缓存）本身三面零覆盖——卸载递归删连带删训练
      活动、训练课、设置与缓存，再无恢复。精确相等即
      危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Zwift') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\TrainerRoad') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\goldencheetah.org') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\MyWhoosh') or
    { 航空飞行计划与飞行模拟辅助工具数据根精确同拒（第二百四十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\ABarthel（Little Navmap 设置/数据库/
      日志簿）、%APPDATA%\Navigraph Charts（window-
      state.json/logs）、%APPDATA%\Orbx\Volanta（logs/
      plugins）与 %APPDATA%\HiFi（Active Sky AS_FS
      数据）本身三面零覆盖——卸载递归删连带删飞行
      计划、日志簿、设置、插件与天气数据，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ABarthel') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Navigraph Charts') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Orbx\Volanta') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\HiFi') or
    { 棋类对弈与分析工具数据根精确同拒（第二百四十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\ChessBase（Engines.UCI 引擎设置）、
      %APPDATA%\Sabaki（围棋 SGF 编辑器设置/引擎/日志）、
      %APPDATA%\Ogatak（围棋 GUI 数据）与
      %APPDATA%\HIARCS Chess（开局书/学习文件/自动保存
      棋局）本身三面零覆盖——卸载递归删连带删引擎
      设置、棋谱、分析数据与开局书，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ChessBase') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Sabaki') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Ogatak') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\HIARCS Chess') or
    { 虚拟桌面跑团与地图制作工具数据根精确同拒（第二百四十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\SmiteWorks\Fantasy Grounds（战役/角色/
      扩展/模块/规则集/棋子）、
      %LOCALAPPDATA%\FoundryVTT（世界/模块/系统/配置）、
      %APPDATA%\Dungeondraft（配置/素材包）与
      %APPDATA%\Wonderdraft（素材包/笔刷/主题）本身
      三面零覆盖——卸载递归删连带删战役、世界、地图
      素材与设置，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SmiteWorks\Fantasy Grounds') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\FoundryVTT') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Dungeondraft') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Wonderdraft') or
    { 游戏模组管理器工具数据根精确同拒（第二百四十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Vortex（模组档案/暂存/下载/配置）、
      %APPDATA%\r2modmanPlus-local（各游戏 profiles/
      缓存/配置）、%APPDATA%\Thunderstore Mod Manager
      （DataFolder 各游戏 profiles/缓存）与
      %APPDATA%\CurseForge（agent/logs/设置缓存）本身
      三面零覆盖——卸载递归删连带删模组档案、
      profiles、缓存与设置，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Vortex') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\r2modmanPlus-local') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Thunderstore Mod Manager') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\CurseForge') or
    { 漫画阅读与管理工具数据根精确同拒（第二百四十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\YACReader（书库设置/阅读数据）、
      %APPDATA%\cYo\ComicRack（书库数据库/脚本/设置）、
      %APPDATA%\cYo\ComicRack Community Edition
      （书库数据库/脚本/设置）与 %APPDATA%\OpenComic
      （书库/书签/设置）本身三面零覆盖——卸载递归删
      连带删书库数据、脚本、书签与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\YACReader') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\cYo\ComicRack') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\cYo\ComicRack Community Edition') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\OpenComic') or
    { 电子书阅读与编辑工具数据根精确同拒（第二百四十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\sigil-ebook\sigil（偏好/词典/模板/
      工作区）、%APPDATA%\EDRLab.ThoriumReader（导入
      出版物/书库数据库/书签/批注）、
      %APPDATA%\koodo-reader（书库图书/封面/配置数据库/
      笔记/进度）与 %LOCALAPPDATA%\Kobo\Kobo Desktop
      Edition（同步 kepub 图书/Kobo.sqlite）本身三面
      零覆盖——卸载递归删连带删偏好、出版物、书库
      数据、笔记与设置，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\sigil-ebook\sigil') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\EDRLab.ThoriumReader') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\koodo-reader') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Kobo\Kobo Desktop Edition') or
    { 食谱管理软件数据根精确同拒（第二百四十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Paprika Recipe Manager 3（食谱
      数据库/照片/餐单/购物清单）、
      %LOCALAPPDATA%\DVO\Cook'n（食谱数据库工作区/
      食谱集/设置）、%LOCALAPPDATA%\Radium Technologies\
      Living Cookbook（食谱数据库/食材/设置）与
      %ProgramData%\MasterCook 20（MC World 数据/
      食谱集/收藏状态）本身三面零覆盖——卸载递归删
      连带删食谱、数据库、餐单与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Paprika Recipe Manager 3') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\DVO\Cook''n') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Radium Technologies\Living Cookbook') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\MasterCook 20') or
    { 刺绣制版软件数据根精确同拒（第二百四十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %ProgramData%\Wilcom\Hatch Embroidery（自定义
      字体/资产/版本状态）、%ProgramData%\Wilcom\
      EmbroideryStudio（设计模板/自定义资产）、
      %ProgramData%\BERNINA\BERNINA Embroidery（边框/
      字体/纹样/印章/模板/默认设置）与
      %APPDATA%\EMBIRD64（用户数据/插件/设置）本身
      三面零覆盖——卸载递归删连带删刺绣资产、模板、
      字体与设置，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Wilcom\Hatch Embroidery') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Wilcom\EmbroideryStudio') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\BERNINA\BERNINA Embroidery') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\EMBIRD64') or
    { 家装设计软件数据根精确同拒（第二百四十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\eTeks\Sweet Home 3D（偏好/导入
      家具/纹理/插件/恢复）、%APPDATA%\Chief
      Architect Inc（程序偏好）、%APPDATA%\IMSI
      Design（FloorPlan 用户数据/设置）与
      %ProgramData%\IMSI Design（共享 FloorPlan
      数据）本身三面零覆盖——卸载递归删连带删家装
      资产、库、模板与设置，再无恢复。精确相等即
      危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\eTeks\Sweet Home 3D') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Chief Architect Inc') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\IMSI Design') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\IMSI Design') or
    { 刻字裁切机软件数据根精确同拒（第二百四十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\com.aspexsoftware.Silhouette_Studio
      （偏好/自定义材料设置）、%ProgramData%\
      com.aspexsoftware.Silhouette_Studio.8（本地
      设计库）、%APPDATA%\SignCut（Pro 1 裁切机
      设置）与 %APPDATA%\SignCut 2（Pro 2 裁切机
      设置）本身三面零覆盖——卸载递归删连带删设计
      库、自定义材料、偏好与裁切机设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\com.aspexsoftware.Silhouette_Studio') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\com.aspexsoftware.Silhouette_Studio.8') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SignCut') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SignCut 2') or
    { 积木建模软件数据根精确同拒（第二百五十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Stud.io（自定义零件/装饰/
      调色板）、%LOCALAPPDATA%\Stud.io Backup
      （自定义零件与调色板备份）、%APPDATA%\LDCad
      （配置/零件箱/脚本）与 %LOCALAPPDATA%\
      LPub3D Software\LPub3D（配置/零件库/渲染
      设置）本身三面零覆盖——卸载递归删连带删自
      定义零件、装饰、调色板、配置、脚本、零件库
      与渲染设置，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Stud.io') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Stud.io Backup') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\LDCad') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\LPub3D Software\LPub3D') or
    { 剧本与长篇写作软件数据根精确同拒（第二百五十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Final Draft（数据/语言文件/剧本
      备份）、%APPDATA%\Fade In（词典/模板/自动
      保存备份/快捷键映射）、%LOCALAPPDATA%\
      LiteratureAndLatte\Scrivener（项目模板/布局/
      编译设置/剧本格式/个人词表/主题/自动备份）与
      %LOCALAPPDATA%\Movie Magic Screenwriter
      （设置）本身三面零覆盖——卸载递归删连带删剧本
      备份、模板、布局、编译与剧本格式设置、词典、
      词表、主题与设置，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Final Draft') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Fade In') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\LiteratureAndLatte\Scrivener') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Movie Magic Screenwriter') or
    { 直播制作软件数据根精确同拒（第二百五十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\slobs-client（Streamlabs Desktop
      用户数据/场景集合/设置/缓存）、%ProgramData%\
      XSplit\Broadcaster（演示文稿备份/崩溃转储）、
      %APPDATA%\Wirecast（偏好设置）与
      %APPDATA%\ManyCam（设置/日志）本身三面零
      覆盖——卸载递归删连带删场景集合、演示文稿备份、
      偏好设置、设置、日志与缓存，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\slobs-client') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\XSplit\Broadcaster') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Wirecast') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ManyCam') or
    { 屏幕录制软件数据根精确同拒（第二百五十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\TechSmith\Camtasia（Camtasia
      授权与应用数据）、%APPDATA%\Loom（日志/设置）、
      %APPDATA%\Blueberry（FlashBack 录制设置）与
      %LOCALAPPDATA%\Movavi\Screen Recorder（缓存/
      应用数据）本身三面零覆盖——卸载递归删连带删授权
      与应用数据、日志、设置与缓存，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\TechSmith\Camtasia') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Loom') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Blueberry') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Movavi\Screen Recorder') or
    { 词典翻译软件数据根精确同拒（第二百五十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\GoldenDict（GoldenDict 配置与索引）、
      %APPDATA%\DeepL Voice（设置、会议转写与日志）、
      %LOCALAPPDATA%\Yodao\DeskDict（有道词典设置、
      生词本与离线词库）与 %LOCALAPPDATA%\
      Francochinois\eudic（欧路词典本地词典、学习
      数据与缓存）本身三面零覆盖——卸载递归删连带删
      配置、转写、生词本、词库与学习数据，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GoldenDict') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\DeepL Voice') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Yodao\DeskDict') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Francochinois\eudic') or
    { 统计分析软件数据根精确同拒（第二百五十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\RStudio（RStudio 内部状态、打开
      文档、未保存源文件与日志）、%APPDATA%\IBM\
      SPSS Statistics（SPSS Statistics 用户偏好与已装
      扩展）、%LOCALAPPDATA%\OriginLab（Origin 已装
      应用、模板与定制数据）与 %APPDATA%\
      GraphPad Software\Prism（Prism 偏好、配色方案、
      自定义方程与日志）本身三面零覆盖——卸载递归删
      连带删状态、未保存源文件、偏好、扩展、应用、
      模板、方程与日志，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\RStudio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\IBM\SPSS Statistics') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\OriginLab') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GraphPad Software\Prism') or
    { 模拟赛车伴随工具数据根精确同拒（第二百五十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\SimHubWpf（SimHub 设置、许可证
      激活与启动偏好）、%LOCALAPPDATA%\Britton_IT_Ltd
      （CrewChief 配置文件与全部设置）、
      %LOCALAPPDATA%\Racelabapps（RaceLab 本地安装
      与设置数据）与 %APPDATA%\Kapps（Kapps 设置，
      官方 FAQ 指明备份此夹）本身三面零覆盖——卸载
      递归删连带删设置、许可证激活、配置、布局与
      叠加层偏好，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\SimHubWpf') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Britton_IT_Ltd') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Racelabapps') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Kapps') or
    { 软件定义无线电接收与解码工具数据根精确同拒（第二百五十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\SDR-RADIO.com (V3)（SDR Console 收藏、
      滤波器定义与卫星 TLE 缓存）、%APPDATA%\f4exb\
      SDRangel（SDRangel 配置与航空数据库等下载数据）、
      %APPDATA%\SDRplay（SDRuno 设置 ini 与日志）与
      %APPDATA%\UniTrunker（UniTrunker.xml 电台系统
      数据与 Configure.xml 接收机配置）本身三面
      零覆盖——卸载递归删连带删收藏、滤波器定义、配置、
      设置与电台系统数据，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SDR-RADIO.com (V3)') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\f4exb\SDRangel') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SDRplay') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\UniTrunker') or
    { 像素画与精灵图编辑工具数据根精确同拒（第二百五十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Aseprite（aseprite.ini 偏好、自定义
      画笔、快捷键与 sessions 恢复备份）、
      %LOCALAPPDATA%\Piskel（User Data 本地数据与
      缓存）、%APPDATA%\PyxelEdit（local store
      settings 快捷键与日志）与 %APPDATA%\
      Pixelorama（config.ini 设置、logs 与 layouts）
      本身三面零覆盖——卸载递归删连带删偏好、画笔、
      快捷键、恢复备份、设置与布局，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Aseprite') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Piskel') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PyxelEdit') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Pixelorama') or
    { 扫描与OCR工具数据根精确同拒（第二百五十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\ABBYY（FineReader 设置与用户
      词典）、%APPDATA%\NAPS2（profiles.xml/
      config.xml 扫描配置档与 OCR 组件）、
      %APPDATA%\LaserSoft Imaging（SilverFast
      偏好与 NegaFix 配置档）与 %APPDATA%\
      ScanSoft\OmniPage18（OmniPage 分区/增强
      模板、训练文件、用户词典与工作流）本身
      三面零覆盖——卸载递归删连带删设置、配置档、
      模板、词典与工作流，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ABBYY') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\NAPS2') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\LaserSoft Imaging') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ScanSoft\OmniPage18') or
    { 桌面壁纸与桌面小部件工具数据根精确同拒（第二百六十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Rainmeter（Rainmeter.ini 设置、
      布局与插件）、%LOCALAPPDATA%\Lively
      Wallpaper（壁纸与设置）、%LOCALAPPDATA%\
      DisplayFusion（壁纸历史、日志与生成壁纸
      文件）与 %APPDATA%\Stardock\Fences（布局
      快照、备份与排障日志）本身三面零覆盖——卸载
      递归删连带删设置、布局、壁纸、历史、快照与
      备份，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Rainmeter') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Lively Wallpaper') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\DisplayFusion') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Stardock\Fences') or
    { BIM建筑信息模型工具数据根精确同拒（第二百六十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Autodesk\Revit（各版本 Revit.ini、
      快捷键与插件）、%APPDATA%\Graphisoft
      （Archicad 偏好、工作环境与 Teamwork 缓存）、
      %APPDATA%\Nemetschek\Vectorworks（各版本库、
      插件、设置与工作区）与 %LOCALAPPDATA%\
      Trimble\Tekla Structures（各版本 user.ini、
      选项与功能区定制）本身三面零覆盖——卸载
      递归删连带删设置、快捷键、插件、偏好、工作
      环境、库、工作区与定制，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Autodesk\Revit') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Graphisoft') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Nemetschek\Vectorworks') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Trimble\Tekla Structures') or
    { UI原型设计工具数据根精确同拒（第二百六十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Figma（桌面版 Desktop/
      DesktopProfile 缓存与会话）、
      %LOCALAPPDATA%\Axure（本地设置与各版本
      自动保存项目备份）、%APPDATA%\Balsamiq\
      Balsamiq Wireframes（Support Folder 项目
      备份 LocalFiles/UnsavedFiles）与
      %LOCALAPPDATA%\Justinmind（Default 日志
      与工作区配置）本身三面零覆盖——卸载
      递归删连带删缓存、会话、设置、自动保存
      备份、项目备份与工作区配置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Figma') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Axure') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Balsamiq\Balsamiq Wireframes') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Justinmind') or
    { 服装制版与3D试衣工具数据根精确同拒（第二百六十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\CLO（CLO/Marvelous
      Designer 应用数据）、%LOCALAPPDATA%\
      Browzwear\VStitcher（VStitcher 插件
      与日志）、%APPDATA%\Seamly2DTeam
      （Seamly2D 设置 ini）与 %LOCALAPPDATA%\
      Seamly2D（Seamly2D 运行日志）本身
      三面零覆盖——卸载递归删连带删应用数据、
      插件、日志与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\CLO') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Browzwear\VStitcher') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Seamly2DTeam') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Seamly2D') or
    { 航海导航软件数据根精确同拒（第二百六十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %ProgramData%\opencpn（OpenCPN 配置、
      航点/航线/航迹与日志）、%LOCALAPPDATA%\
      Rose Point Navigation Systems（Coastal
      Explorer 数据文件夹）、%ProgramData%\
      TimeZero（TimeZero 偏好与记录数据）与
      %ProgramData%\Expedition（Expedition
      日志/归档/配置与 marks 数据库）本身
      三面零覆盖——卸载递归删连带删配置、航点、
      航线、航迹、偏好、日志与数据库，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\\opencpn') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Rose Point Navigation Systems') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\\TimeZero') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\\Expedition') or
    { 语言学田野调查工具数据根精确同拒（第二百六十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Praat（Praat 偏好、按钮文件与
      插件）、%ProgramData%\SIL\FieldWorks（FLEx
      项目文件夹与 Linked Files）、
      %LOCALAPPDATA%\SayMore（SayMore.settings
      设置）与 %LOCALAPPDATA%\SIL\Bloom（Bloom
      ReaderTools 设置、Collections 与
      localizations）本身三面零覆盖——卸载递归
      删连带删偏好、项目、设置与收藏集，再无
      恢复。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Praat') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\\SIL\FieldWorks') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\SayMore') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\SIL\Bloom') or
    { 圣经研读工具数据根精确同拒（第二百六十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Logos（Logos 程序、Data
      资源库与索引）、%LOCALAPPDATA%\Verbum
      （Verbum 程序、Data 资源库与索引）、
      %LOCALAPPDATA%\Accordance（Accordance
      Preferences 偏好与设置）与 %APPDATA%\The Word
      （theWord 用户模块与 config 配置）本身三面
      零覆盖——卸载递归删连带删资源库、偏好与
      用户模块，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Logos') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Verbum') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Accordance') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\The Word') or
    { 2D动画与漫画绘画工具数据根精确同拒（第二百六十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Toon Boom Animation（Harmony
      偏好与设置）、%APPDATA%\CELSYSUserData
      （Clip Studio Paint 用户数据、素材与设置）、
      %APPDATA%\Pencil2D（预设与笔刷）与
      %LOCALAPPDATA%\FireAlpaca（配置、笔刷与
      预设）本身三面零覆盖——卸载递归删连带删
      偏好、素材、预设与笔刷，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Toon Boom Animation') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\CELSYSUserData') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Pencil2D') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\FireAlpaca') or
    { 数学与数值计算软件数据根精确同拒（第二百六十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Mathematica（Wolfram 用户基目录：
      偏好、初始化与应用包）、%APPDATA%\MathWorks
      （MATLAB 设置、布局与命令历史）、
      %APPDATA%\Scilab（SCIHOME 偏好与历史）与
      %APPDATA%\octave（GNU Octave GUI 设置与历史）
      本身三面零覆盖——卸载递归删连带删偏好、
      应用包、设置与历史，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Mathematica') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\MathWorks') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Scilab') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\octave') or
    { 乐谱制版软件数据根精确同拒（第二百六十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\MakeMusic（Finale 偏好、模板与
      配置）、%APPDATA%\Avid\Sibelius（Sibelius
      谱面样式、稿纸、播放配置与偏好）、
      %APPDATA%\tuxguitar（TuxGuitar 配置、历史、
      调弦与模板）与 %APPDATA%\Steinberg\Dorico 6
      （Dorico 用户配置）本身三面零覆盖——卸载
      递归删连带删偏好、模板、样式、配置与历史，
      再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\MakeMusic') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Avid\Sibelius') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\tuxguitar') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Steinberg\Dorico 6') or
    { 自酿与酒窖管理软件数据根精确同拒（第二百七十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\BeerSmith3（BeerSmith 配方、设备
      档案、原料与自动备份）、
      %APPDATA%\BeerTools Pro（BeerTools Pro
      Library.rsd 自定义原料、设备、库存、水质
      档案与风格）、%APPDATA%\brewtarget
      （Brewtarget database.sqlite 配方与选项）与
      %APPDATA%\winelib（WineLib 酒窖、品酒日志
      与数据库）本身三面零覆盖——卸载递归删连带
      删配方、档案、原料、库数据与酒窖记录，
      再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\BeerSmith3') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\BeerTools Pro') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\brewtarget') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\winelib') or
    { 交通仿真与行人疏散软件数据根精确同拒（第二百七十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Aimsun\Aimsun Next（Aimsun Next
      表格视图配置与日志）、
      %APPDATA%\PTV Vision\PTV Vissim 2026
      （Vissim defaults.inpx 与 defaults.layx
      默认值）、%APPDATA%\PTV Vision\PTV Visum 2023
      （Visum licenses.data 许可缓存与用户数据）与
      %APPDATA%\Pathfinder（Pathfinder.props
      用户偏好）本身三面零覆盖——卸载递归删连带删
      仿真设置、默认值、许可缓存与偏好，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Aimsun\Aimsun Next') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\PTV Vision\PTV Vissim 2026') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\PTV Vision\PTV Visum 2023') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Pathfinder') or
    { 摄影测量与实景三维重建软件数据根精确同拒（第二百七十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Agisoft\Metashape Pro
      （Metashape Pro 用户脚本与设置）、
      %LOCALAPPDATA%\pix4d（PIX4Dmapper 用户数据
      与许可状态）、%APPDATA%\DJI Terra（DJI
      Terra 重建缓存与日志）与
      %LOCALAPPDATA%\Autodesk\Autodesk ReCap
      （ReCap 用户数据、缓存与导入临时文件）本身
      三面零覆盖——卸载递归删连带删脚本、设置、
      许可状态、缓存与日志，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Agisoft\Metashape Pro') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\pix4d') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\DJI Terra') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Autodesk\Autodesk ReCap') or
    { 测绘与大地测量数据处理软件数据根精确同拒（第二百七十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Trimble\Trimble Business Center
      （TBC 配置、项目模板与 User.options）、
      %APPDATA%\Carlson Software（Carlson Survey
      支持与用户文件）、%APPDATA%\MicroSurvey\MSCAD
      （MicroSurvey CAD 工作区与系统设置）与
      %APPDATA%\Blue Marble Geographics\Geographic
      Calculator x64（单用户工作区、设置与自定义
      大地测量数据源）本身三面零覆盖——卸载递归删
      连带删配置、模板、符号库、工作区设置与自定义
      坐标系数据，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Trimble\Trimble Business Center') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Carlson Software') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\MicroSurvey\MSCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Blue Marble Geographics\Geographic Calculator x64') or
    { 显示器色彩校准与ICC特性文件软件数据根精确同拒（第二百七十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\DisplayCAL（配置、storage 与 logs）、
      %LOCALAPPDATA%\Datacolor（Spyder Common 设置）、
      %LOCALAPPDATA%\Calibrite\calibrite PROFILER
      （profiles 与 presets）与 %PROGRAMDATA%\X-Rite\
      i1Profiler（ColorSpaceRGB 工作流与测量参考）
      本身三面零覆盖——卸载递归删连带删校准设置、
      ICC 特性文件、预设与测量工作流，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\DisplayCAL') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Datacolor') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\\Calibrite\calibrite PROFILER') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\\X-Rite\i1Profiler') or
    { 文本扩展与片段管理软件数据根精确同拒（第二百七十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\PhraseExpress（phrases.pexdb 片段库与
      config.xml）、%APPDATA%\espanso（config 与 match
      YAML）、%APPDATA%\Beeftext（comboList.json 片段库）
      与 %PROGRAMDATA%\PhraseExpress（全用户默认
      config.xml）本身三面零覆盖——卸载递归删连带删片段
      库、触发词与扩展设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\PhraseExpress') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\espanso') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Beeftext') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\\PhraseExpress') or
    { 游戏开发引擎与编辑器软件数据根精确同拒（第二百七十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Godot（编辑器数据与设置、导出模板与
      app_userdata）、%APPDATA%\Unity（Asset Store 下载
      包）、%APPDATA%\GameMakerStudio2（用户设置与偏好）
      与 %PROGRAMDATA%\GameMakerStudio2（系统设置、运行时
      与构建工具）本身三面零覆盖——卸载递归删连带删编辑器
      设置、导出模板、下载资产包、偏好与运行时，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Godot') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\Unity') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\\GameMakerStudio2') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\\GameMakerStudio2') or
    { LaTeX 排版工具软件数据根精确同拒（第二百七十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\MiKTeX（用户配置与安装树）、
      %LOCALAPPDATA%\MiKTeX（用户数据树）、
      %APPDATA%\texstudio（编辑器设置、会话与补全
      数据）与 %APPDATA%\TUG\TeXworks（资源目录：
      补全、配置、词典与模板）本身三面零覆盖——卸载
      递归删连带删 TeX 配置、已装宏包、编辑器设置
      与模板，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\MiKTeX') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\MiKTeX') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\texstudio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\TUG\TeXworks') or
    { 磁盘空间分析工具软件数据根精确同拒（第二百七十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\WizTree3（WizTree 设置文件）、
      %APPDATA%\JAM Software\TreeSize（扫描历史）、
      %APPDATA%\JAM Software\TreeSize Professional
      （XML 配置文件）与
      %APPDATA%\JAM Software\TreeSize Free（设置）
      本身三面零覆盖——卸载递归删连带删分析器设置、
      扫描历史与配置文件，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\WizTree3') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\JAM Software\TreeSize') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\JAM Software\TreeSize Professional') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\JAM Software\TreeSize Free') or
    { 卡拉OK软件数据根精确同拒（第二百七十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Doblon\Siglos Karaoke Professional
      （设置痕迹）、
      %LOCALAPPDATA%\Doblon\Siglos Karaoke
      Professional（siglos.db 歌曲库）、
      %APPDATA%\Doblon\Siglos Karaoke Player
      （Visualizations 可视化插件）与
      %APPDATA%\Doblon\Karaoke Video Creator
      （Backgrounds 背景）本身三面零覆盖——
      卸载递归删连带删歌曲库、设置、插件与背景，
      再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Doblon\Siglos Karaoke Professional') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Doblon\Siglos Karaoke Professional') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Doblon\Siglos Karaoke Player') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Doblon\Karaoke Video Creator') or
    { 占星软件数据根精确同拒（第二百八十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Astrolabe\SolarFireX
      （漫游星盘档案）、
      %LOCALAPPDATA%\Astrolabe\SolarFireX
      （本地星盘档案）、
      %LOCALAPPDATA%\TimePassages
      （日志与崩溃转储）与
      %LOCALAPPDATA%\HorosaDesktop
      （桌面运行时数据）本身三面零覆盖——
      卸载递归删连带删星盘档案、设置、日志与
      运行时数据，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Astrolabe\SolarFireX') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Astrolabe\SolarFireX') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\TimePassages') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\HorosaDesktop') or
    { 天文馆星图软件数据根精确同拒（第二百八十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Simulation Curriculum\Starry Night Prefs
      （Starry Night 7 Sky Data 覆写与偏好）、
      %LOCALAPPDATA%\Simulation Curriculum\Starry Night 8 Prefs
      （Starry Night 8 Sky Data 覆写与偏好）、
      %LOCALAPPDATA%\skychart
      （Cartes du Ciel 配置与数据库）与
      %APPDATA%\Knightware\Deep-Sky Planner 9
      （应用数据与轨道根数）本身三面零覆盖——
      卸载递归删连带删 Sky Data、偏好、配置、
      数据库与观测数据，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Simulation Curriculum\Starry Night Prefs') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Simulation Curriculum\Starry Night 8 Prefs') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\skychart') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Knightware\Deep-Sky Planner 9') or
    { 声学测量与房间校正软件数据根精确同拒（第二百八十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %USERPROFILE%\REW（REW 诊断日志、测量临时
      副本与 rewprefs.txt 偏好）、Documents\Smaart Suite
      （Smaart 配置与麦克风校正曲线）、
      %LOCALAPPDATA%\Sonarworks\SoundID Reference
      （扬声器/耳机校准档案、麦克风档案与
      Systemwide 配置）与 %LOCALAPPDATA%\ARC Genesis
      （ARC Genesis 麦克风校准文件）本身三面
      零覆盖——卸载递归删连带删测量日志、配置、
      校准档案与校正数据，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\REW') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Smaart Suite') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Sonarworks\SoundID Reference') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\ARC Genesis') or
    { Git图形客户端软件数据根精确同拒（第二百八十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\.gitkraken（GitKraken Desktop
      profiles、偏好与集成状态）、
      %LOCALAPPDATA%\Atlassian\SourceTree
      （SourceTree 书签、打开标签页、托管账号、
      自定义动作与日志）、
      %APPDATA%\GitHub Desktop（GitHub Desktop
      用户数据与日志）与 %APPDATA%\syntevo\SmartGit
      （SmartGit 各主版本设置目录、许可证与日志）
      本身三面零覆盖——卸载递归删连带删
      profiles、偏好、书签、仓库列表、设置与
      日志，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\.gitkraken') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Atlassian\SourceTree') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GitHub Desktop') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\syntevo\SmartGit') or
    { 网络抓包与代理调试软件数据根精确同拒（第二百八十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %APPDATA%\Wireshark（Wireshark 个人配置：
      profiles、偏好、过滤器与插件）、
      Documents\Fiddler2（Fiddler Classic Captures
      历史、Scripts 与 Inspectors）、
      %APPDATA%\Charles（Charles charles.config）与
      %USERPROFILE%\.mitmproxy（mitmproxy
      config.yaml 与 CA 证书文件）本身三面
      零覆盖——卸载递归删连带删 profiles、抓包
      历史、脚本、配置与证书，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Wireshark') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Fiddler2') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Charles') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.mitmproxy') or
    { 电路仿真软件数据根精确同拒（第二百八十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\LTspice（LTspice 库、符号与
      示例）、%PROGRAMDATA%\National Instruments\
      Circuit Design Suite（Multisim 主元件
      数据库）、%PROGRAMDATA%\Labcenter
      Electronics\Proteus 9 Professional（Proteus
      库、示例与 MCAD 模型）与 %APPDATA%\SIMetrix
      Technologies\SIMetrix800（SIMetrix 用户器件
      目录与配置）本身三面零覆盖——卸载递归删连带
      删库、符号、元件数据库、模型与配置，再无
      恢复。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\LTspice') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\National Instruments\Circuit Design Suite') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Labcenter Electronics\Proteus 9 Professional') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SIMetrix Technologies\SIMetrix800') or
    { 化学结构与分子建模软件数据根精确同拒
      （第二百八十六批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\OpenChemistry\Avogadro
      （Avogadro 用户插件与数据）、%USERPROFILE%\
      chemaxon（MarvinSketch 配置、模板与同源
      基团定义）、%PROGRAMDATA%\
      PerkinElmerInformatics（ChemDraw Items
      偏好、模板、昵称与热键）与
      %LOCALAPPDATA%\UCSF\ChimeraX（ChimeraX
      偏好、历史与用户束）本身三面零覆盖——卸载
      递归删连带删插件、模板、偏好、昵称与束，
      再无恢复。精确相等即危险；专用子目录照常
      放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\OpenChemistry\Avogadro') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\chemaxon') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\PerkinElmerInformatics') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\UCSF\ChimeraX') or
    { 显微成像与生物图像分析软件数据根精确同拒
      （第二百八十七批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %USERPROFILE%\.imagej（ImageJ/Fiji IJ_Prefs
      偏好）、%APPDATA%\QuPath（QuPath 按版本
      扩展与用户数据）、%LOCALAPPDATA%\napari
      （napari 按环境 settings.yaml 设置）与
      %LOCALAPPDATA%\Micro-Manager
      （Micro-Manager 用户档案与采集设置）本身
      三面零覆盖——卸载递归删连带删偏好、扩展、
      设置与档案，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.imagej') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\QuPath') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\napari') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Micro-Manager') or
    { 遥感与地理空间影像处理软件数据根精确同拒
      （第二百八十八批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\SNAP（ESA SNAP Desktop 配置、
      偏好与扩展模块）、%USERPROFILE%\.idl
      （ENVI 偏好、扩展与自定义代码）、
      %LOCALAPPDATA%\GlobalMapper（Global Mapper
      自定义设置、着色器与在线源）与
      %APPDATA%\ESRI\ArcGISPro（ArcGIS Pro
      漫游收藏与设置）本身三面零覆盖——卸载
      递归删连带删配置、偏好、扩展与设置，
      再无恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SNAP') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.idl') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\GlobalMapper') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ESRI\ArcGISPro') or
    { 动作捕捉与运动分析软件数据根精确同拒
      （第二百八十九批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\Kinovea（Kinovea 偏好、插件与
      镜头标定）、%APPDATA%\Vicon（Vicon Nexus
      私有配置）、%APPDATA%\Qualisys（Qualisys
      QTM 项目预设）与
      %ProgramData%\OptiTrack\Motive（OptiTrack
      Motive 预设与设备配置）本身三面零覆盖——
      卸载递归删连带删偏好、配置、预设与设备
      配置，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Kinovea') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Vicon') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Qualisys') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\OptiTrack\Motive') or
    { 医学影像 DICOM 查看与分割软件数据根精确同拒
      （第二百九十批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\RadiAnt（RadiAnt DICOM 查看器
      设置与 PACS 节点）、%APPDATA%\MicroDicom
      （MicroDicom 设置与影像缓存索引）、
      %APPDATA%\ITK-SNAP（ITK-SNAP 分割预设
      与工作区）与 %APPDATA%\NA-MIC（3D Slicer
      扩展与模块配置）本身三面零覆盖——卸载
      递归删连带删设置、节点、索引、预设与
      配置，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\RadiAnt') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\MicroDicom') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ITK-SNAP') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\NA-MIC') or
    { 水文与水动力模拟软件数据根精确同拒
      （第二百九十一批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\EPASWMM（EPA SWMM 个人设置）、
      %APPDATA%\DHI\MIKE+（MIKE+ 用户偏好与
      背景地图缓存）、%LOCALAPPDATA%\HEC
      （HEC-RAS Mapper 地图设置与网络地图定义）
      与 %APPDATA%\Deltares（Deltares
      CoDeS/Delft3D 模型工作目录与设置）本身
      三面零覆盖——卸载递归删连带删设置、偏好、
      缓存与模型工作目录，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\EPASWMM') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\DHI\MIKE+') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\HEC') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Deltares') or
    { 工业自动化 PLC 编程软件数据根精确同拒
      （第二百九十二批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\CODESYS（CODESYS IDE 设置、配置
      档案与编辑器布局）、
      %APPDATA%\Siemens\Automation（TIA Portal
      用户设置与用户 Add-In）、
      %LOCALAPPDATA%\Rockwell Automation（Studio
      5000 模板、启动器与激活数据）与
      %APPDATA%\Beckhoff（TwinCAT 库仓库与
      EtherCAT 缓存）本身三面零覆盖——卸载递归
      删连带删设置、档案、库与激活数据，再无
      恢复。精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\CODESYS') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Siemens\Automation') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Rockwell Automation') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Beckhoff') or
    { CAE 工程仿真软件数据根精确同拒
      （第二百九十三批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\Ansys（Ansys 各版用户设置与 HPC
      许可偏好，官方 Licensing Guide A 级）、
      %USERPROFILE%\.comsol（COMSOL 各版偏好目录
      与 Model Manager 服务器设置/日志，官方文档
      A 级）、%LOCALAPPDATA%\CD-adapco（Simcenter
      STAR-CCM+ 各版用户设置与已存服务器配置，
      Siemens 官方社区支持文 B 级）与
      %LOCALAPPDATA%\MSC\MSC_Apex（MSC Apex
      配置，用户设置/调色板/日志指向，Cadence
      厂商社区 B 级）本身三面零覆盖——卸载递归
      删连带删设置、偏好与配置，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Ansys') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.comsol') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\CD-adapco') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\MSC\MSC_Apex') or
    { 结构工程分析设计软件数据根精确同拒
      （第二百九十四批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %LOCALAPPDATA%\Computers and Structures
      （ETABS/SAP2000 各版用户设置子目录，CSI
      官方 ReadMe A 级）、
      %LOCALAPPDATA%\Bentley\Engineering
      （STAAD.Pro 各版 Default 界面定制/最近
      文件/截面映射，Bentley 官方 KB A 级）、
      %LOCALAPPDATA%\Dlubal（RFEM 6/RSTAB 9
      工作目录与 configs，Dlubal 官方 KB A 级）
      与 %LOCALAPPDATA%\SCIA（SCIAEngineer 各版
      User.config 热键/布局，SCIA 官方 FAQ
      A 级）本身三面零覆盖——卸载递归删连带
      删设置、定制与配置，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Computers and Structures') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Bentley\Engineering') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Dlubal') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\SCIA') or
    { 机械CAD设计软件数据根精确同拒
      （第二百九十五批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\SOLIDWORKS（SOLIDWORKS 各版
      子目录日志与应用数据，SOLIDWORKS 官方站
      A 级）、%APPDATA%\PTC（Creo Parametric
      ProENGINEER\Wildfire\.wf\.Settings 界面
      定制与 mapkeys，PTC 官方 Help A 级）、
      %APPDATA%\DassaultSystemes（CATIA/
      3DEXPERIENCE CATSettings 用户偏好与定制，
      Dassault 官方社区 A 级）与
      %APPDATA%\Bricsys（BricsCAD 各版
      RoamableRootFolder 定制/绘图样式/支持
      文件，Bricsys 官方 Help A 级）本身三面
      零覆盖——卸载递归删连带删设置、定制与
      支持文件，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SOLIDWORKS') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PTC') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\DassaultSystemes') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Bricsys') or
    { 3D动画与影视制作软件数据根精确同拒
      （第二百九十六批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\Maxon（Cinema 4D 各版偏好/布局/
      快捷键/插件/userrepository 用户资产库，Maxon
      官方 support KB A 级）、
      %LOCALAPPDATA%\Autodesk\3dsMax（3ds Max
      各年/语言版用户数据与启动脚本，Autodesk
      官方 Help A 级）、%LOCALAPPDATA%\Reallusion
      （iClone/Character Creator 日志与
      RLDownloads 下载件，Reallusion 官方论坛
      A 级）与 %APPDATA%\Luxology（Modo 配置/
      Configs/Scripts，Foundry 官方 support
      A 级）本身三面零覆盖——卸载递归删连带删
      设置、定制与用户资产，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Maxon') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Autodesk\3dsMax') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\Reallusion') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Luxology') or
    { 音频插件与混音软件数据根精确同拒
      （第二百九十七批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\FabFilter（Twin/Timeless/Saturn
      等各插件 Component Presets 分段预设，
      FabFilter 官方 help A 级）、
      %APPDATA%\Universal Audio（UAD 偏好与
      Console Sessions 会话，Universal Audio
      官方 help A 级）、%APPDATA%\Waves Audio
      （Waves 插件 Preferences/Caches，Waves
      官方 support A 级）与
      %APPDATA%\Valhalla DSP, LLC（ValhallaRoom/
      ValhallaUberMod User Presets 用户预设，
      Valhalla DSP 官方 support/FAQ A 级）本身
      三面零覆盖——卸载递归删连带删预设、会话
      与设置，再无恢复。精确相等即危险；专用
      子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\FabFilter') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Universal Audio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Waves Audio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Valhalla DSP, LLC') or
    { 母带效果与虚拟乐器软件数据根精确同拒
      （第二百九十八批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\IK Multimedia（TONEX 等各产品
      Settings 设置与日志，IK Multimedia 官方
      forum/support A 级）、%APPDATA%\iZotope
      （Ozone Matching EQ 快照等各产品数据，
      iZotope 官方 support A 级）、
      %APPDATA%\Softube（Console 1 User Presets
      用户预设，Softube 官方 user manual A 级）与
      %APPDATA%\MeldaProduction（各插件 .presets
      预设与设置/配置，MeldaProduction 官方
      documentation A 级）本身三面零覆盖——卸载
      递归删连带删预设与设置，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\IK Multimedia') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\iZotope') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Softube') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\MeldaProduction') or
    { DAW与虚拟乐器软件数据根精确同拒
      （第二百九十九批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\Cakewalk（SONAR 各版用户数据
      文件夹，Cakewalk 官方 knowledge base
      A 级）、%APPDATA%\Celemony Software GmbH
      （Melodyne preferences 偏好文件，Celemony
      官方 helpcenter A 级）、%APPDATA%\Spitfire
      Audio（Settings 设置与 spitfire.properties，
      Spitfire Audio 官方 support/手册 A 级）与
      %ProgramData%\Kilohearts（插件工厂内容与
      预设等必需文件，Kilohearts 官方 docs A 级）
      本身三面零覆盖——卸载递归删连带删用户
      数据、偏好、设置与内容，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Cakewalk') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Celemony Software GmbH') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Spitfire Audio') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Kilohearts') or
    { 虚拟乐器与插件预设软件数据根精确同拒
      （第三百批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %ProgramData%\Arturia（Presets 工厂/用户
      预设与 db.db3 预设索引，Arturia 官方
      support FAQ A 级）、%ProgramData%\
      Spectrasonics（STEAM/SAGE 音色库默认
      位置，Spectrasonics 官方 knowledgebase
      A 级）、%ProgramData%\Slate Digital
      （各插件 Presets 预设文件，Slate Digital
      官方 support A 级）与 %APPDATA%\Toontrack
      （EZdrummer/Superior3 的 MidiDB MIDI
      数据库，Toontrack 官方 forum 技术顾问
      A 级）本身三面零覆盖——卸载递归删连带
      删预设、音色库与 MIDI 数据库，再无
      恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Arturia') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Spectrasonics') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Slate Digital') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Toontrack') or
    { 吉他与插件预设软件数据根精确同拒
      （第三百零一批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %ProgramData%\Neural DSP（各插件 Preset
      Files 预设文件，Neural DSP 官方 user
      manual A 级）、%APPDATA%\Overloud
      （TH-U 应用数据与预设库，Cakewalk
      官方 help A 级）、%ProgramData%\
      UnfilteredAudio（Battalion 工厂预设与
      Sample Library 采样库，Unfiltered Audio
      官方 FAQ A 级）与 %APPDATA%\Two notes
      Audio Engineering（Torpedo 虚拟箱体
      Cabinets，Two notes 官方 wiki manual
      A 级）本身三面零覆盖——卸载递归删连带
      删预设、采样库与虚拟箱体，再无
      恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\Neural DSP') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Overloud') or
    SameDir(Full, ExpandConstant('{commonappdata}') +
      '\UnfilteredAudio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Two notes Audio Engineering') or
    { 音频插件预设软件数据根精确同拒
      （第三百零二批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\PositiveGrid（BIAS Amp2
      设置文件，Positive Grid 官方 help
      A 级）、%APPDATA%\Wavesfactory
      （Equalizer 预设与手册，Wavesfactory
      官方 user manual A 级）、%APPDATA%\
      UnitedPlugins（插件预设，UnitedPlugins
      官方 documentation A 级）与 %APPDATA%\
      Audiaire（Zenith 预设，Audiaire 官方
      user manual A 级）本身三面零覆盖——
      卸载递归删连带删设置与预设，再无
      恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PositiveGrid') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Wavesfactory') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\UnitedPlugins') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Audiaire') or
    { 模块与插件预设软件数据根精确同拒
      （第三百零三批 C，同 zip PS1 两 Assert
      %APPDATA%\Kuassa（Amplifikation 设置
      文件，Kuassa 用户手册 A 级）、%APPDATA%\
      Voltage（Voltage Modular 模块预设，
      Cherry Audio 官方 docs A 级）、%APPDATA%\
      Cableguys（ShaperBox 预设，预设包指南
      B 级）与 %APPDATA%\Sound Particles
      （Space Controller 用户预设，用户手册
      B 级）本身三面零覆盖——卸载递归删
      连带删设置与预设，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Kuassa') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Voltage') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Cableguys') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Sound Particles') or
    { 母带插件预设软件数据根精确同拒
      （第三百零四批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\Voxengo（插件设置与预设文件，
      Voxengo 官方用户指南 A 级）、%APPDATA%\
      Klanghelm（DC8C3 用户预设，Klanghelm
      官方手册 A 级）、%APPDATA%\Acon Digital
      （处理器用户预设，Acon Digital 官方指南
      A 级）与 %APPDATA%\Tokyo Dawn Labs
      （TDR SlickEQ M 配置文件，社区实测记录
      B 级）本身三面零覆盖——卸载递归删
      连带删设置与预设，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Voxengo') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Klanghelm') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Acon Digital') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Tokyo Dawn Labs') or
    { 音频插件预设与授权软件数据根精确同拒
      （第三百零五批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\Plugin Alliance（PA 授权
      文件夹，Plugin Alliance 官方支持 A 级）、
      %APPDATA%\D16 Group（Sigmund/LuSH-101
      预设，D16 官方手册 A 级）、%APPDATA%\
      Sonarworks（SoundID VoiceAI 预设资产与
      设置，Sonarworks 官方支持 A 级；
      LOCALAPPDATA 子目录已拒不覆盖此根）与
      %APPDATA%\H9 Control（H9 用户预设与
      预设列表，Eventide 官方论坛记录 B 级）
      本身三面零覆盖——卸载递归删连带删
      授权、预设与设置，再无恢复。精确
      相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Plugin Alliance') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\D16 Group') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Sonarworks') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\H9 Control') or
    { 音频插件用户预设软件数据根精确同拒
      （第三百零六批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %PUBLIC%\Documents\Soundtoys
      （Soundtoys 5 工厂/用户预设，Soundtoys
      官方支持 A 级）、Documents\UVI
      （Falcon User Presets 用户预设，UVI
      官方手册 A 级）、Documents\Blue Cat
      Audio（各插件 Presets 用户预设与
      Skins，Blue Cat Audio 官方手册 A 级）
      与 Documents\PSPaudioware.com（User
      Presets 用户预设，PSP 官方手册镜像
      记录 B 级）本身三面零覆盖——卸载递归
      删连带删用户预设与皮肤，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%PUBLIC}') +
      '\Documents\Soundtoys') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\UVI') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Blue Cat Audio') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\PSPaudioware.com') or
    { 音频插件预设与偏好软件数据根精确同拒
      （第三百零七批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\KORG（wavestate/modwave/
      multi-poly native 偏好文件，KORG 官方
      支持 A 级）、%APPDATA%\SynchroArts
      （Revoice Pro APT/Doubler 用户预设与
      会话模板，Synchro Arts 官方手册 A 级）、
      %APPDATA%\NUGEN Audio（Paragon 用户
      预设，NUGEN cookbook 记录 B 级）与
      %APPDATA%\Modartt（Pianoteq 用户预设
      与 MIDI 映射，Modartt 官方论坛记录
      B 级）本身三面零覆盖——卸载递归删
      连带删用户预设、模板与偏好，再无
      恢复。精确相等即危险；专用子目录
      照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\KORG') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SynchroArts') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\NUGEN Audio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Modartt') or
    { 音频插件厂商预设软件数据根精确同拒
      （第三百零八批 C，同 zip PS1 两 Assert
      精确根集、NSI JarvisRejectSharedRootExact）：
      %APPDATA%\Cytomic（The Glue/The Drop
      预设与 Settings 设置，卸载残留记录
      B 级）、%APPDATA%\LiquidSonics
      （Seventh Heaven Professional User
      Presets 用户预设，评测记录 B 级）、
      Documents\Sugar Bytes（各插件 Presets
      工厂/用户预设，Sugar Bytes 官方手册
      A 级）与 Documents\Sonnox（Oxford
      用户预设 Presets，Sonnox 官方支持
      A 级）本身三面零覆盖——卸载递归删
      连带删用户预设与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Cytomic') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\LiquidSonics') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Sugar Bytes') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Sonnox') or
    { 模拟器用户数据根精确同拒（第三百零九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\iRacing（setups/replays/paints，
      iRacing 官方支持 A 级）、
      Documents\Assetto Corsa（setups/replays）、
      Documents\Automobilista 2（setups）与
      Saved Games\DCS（config/missions）本身
      三面零覆盖——卸载递归删连带删用户调校
      与设置，再无恢复。精确相等即危险；
      专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\iRacing') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Assetto Corsa') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Automobilista 2') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Saved Games\DCS') or
    { 影音创作用户数据根精确同拒（第三百一十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Adobe\Premiere Pro
      （auto-save/previews）、%APPDATA%\
      Adobe\After Effects（settings）、
      %APPDATA%\Blackmagic Design\
      DaVinci Resolve（config/database）与
      Documents\Image-Line\FL Studio
      （projects/presets）本身三面零覆盖——
      卸载递归删连带删用户工程与设置，再无
      恢复。精确相等即危险；专用子目录照常
      放行。 }
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Adobe\Premiere Pro') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Adobe\After Effects') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Blackmagic Design\DaVinci Resolve') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Image-Line\FL Studio') or
    { 游戏开发书库用户数据根精确同拒（第三百一十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Unreal Projects（projects）、
      %LOCALAPPDATA%\UnrealEngine（derived
      data/config）、Documents\Calibre Library
      （books/metadata）与 %APPDATA%\calibre
      （settings/plugins）本身三面零覆盖——
      卸载递归删连带删用户工程与书库，再无
      恢复。精确相等即危险；专用子目录照常
      放行。 }
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Unreal Projects') or
    SameDir(Full, ExpandConstant('{localappdata}') +
      '\UnrealEngine') or
    SameDir(Full, ExpandConstant('{userdocs}') +
      '\Calibre Library') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\calibre') or
    { Jupyterconda用户数据根精确同拒（第三百一十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      %USERPROFILE%\.jupyter（config/kernels）、
      %APPDATA%\jupyter（runtime/config）、
      %USERPROFILE%\miniconda3 与
      %USERPROFILE%\anaconda3（envs/packages）
      本身三面零覆盖——卸载递归删连带删配置
      与整套 Python 环境，再无恢复。精确相等
      即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\.jupyter') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\jupyter') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\miniconda3') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\anaconda3') or
    { NavicatMobaXterm用户数据根精确同拒（第三百一十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Navicat（连接配置）、
      %APPDATA%\PremiumSoft\Navicat（设置）、
      Documents\MobaXterm（会话/宏）与
      %APPDATA%\MobaXterm（配置）
      本身三面零覆盖——卸载递归删连带删
      数据库/远程会话与凭证，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Navicat') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PremiumSoft\Navicat') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\MobaXterm') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\MobaXterm') or
    { ResolumevMix用户数据根精确同拒（第三百一十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Resolume Arena（演出工程）、
      %APPDATA%\Resolume Arena（偏好）、
      Documents\vMix（预设）与
      %APPDATA%\vMix（设置）
      本身三面零覆盖——卸载递归删连带删
      现场演出工程/预设与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Resolume Arena') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Resolume Arena') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\vMix') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\vMix') or
    { TouchDesignerMadMapper用户数据根精确同拒（第三百一十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Derivative（工程）、
      (userappdata)\Derivative（偏好）、
      Documents\MadMapper（演出）与
      (userappdata)\MadMapper（设置）
      本身三面零覆盖——卸载递归删连带删
      现场演出工程与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Derivative') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Derivative') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\MadMapper') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\MadMapper') or
    { BitwigReason用户数据根精确同拒（第三百一十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Bitwig Studio（工程）、
      (userappdata)\Bitwig Studio（设置）、
      Documents\Reason（歌曲）与
      (userappdata)\Reason（设置）
      本身三面零覆盖——卸载递归删连带删
      音乐工程与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Bitwig Studio') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Bitwig Studio') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Reason') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Reason') or
    { KiCadEAGLE用户数据根精确同拒（第三百一十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\KiCad（工程）、
      (userappdata)\kicad（设置）、
      Documents\EAGLE（工程）与
      (userappdata)\Eagle（设置）
      本身三面零覆盖——卸载递归删连带删
      电路板工程与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\KiCad') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\kicad') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\EAGLE') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Eagle') or
    { AltiumDipTrace用户数据根精确同拒（第三百一十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Altium（工程）、
      (userappdata)\Altium（设置）、
      Documents\DipTrace（工程）与
      (userappdata)\DipTrace（设置）
      本身三面零覆盖——卸载递归删连带删
      电路板工程与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Altium') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Altium') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\DipTrace') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\DipTrace') or
    { OrCADEasyEDA用户数据根精确同拒（第三百一十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\OrCAD（工程）、
      (userappdata)\OrCAD（设置）、
      Documents\EasyEDA（工程）与
      (userappdata)\EasyEDA（设置）
      本身三面零覆盖——卸载递归删连带删
      电路板工程与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\OrCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\OrCAD') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\EasyEDA') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\EasyEDA') or
    { PADSZuken用户数据根精确同拒（第三百二十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\PADS（工程）、
      (userappdata)\PADS（设置）、
      Documents\Zuken（工程）与
      (userappdata)\Zuken（设置）
      本身三面零覆盖——卸载递归删连带删
      电路板工程与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\PADS') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PADS') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Zuken') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Zuken') or
    { XpeditionDesignSpark用户数据根精确同拒（第三百二十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Xpedition（工程）、
      (userappdata)\Xpedition（设置）、
      Documents\DesignSpark（工程）与
      (userappdata)\DesignSpark（设置）
      本身三面零覆盖——卸载递归删连带删
      电路板工程与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Xpedition') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Xpedition') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\DesignSpark') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\DesignSpark') or
    { AllegroPulsonix用户数据根精确同拒（第三百二十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Allegro（工程）、
      (userappdata)\Allegro（设置）、
      Documents\Pulsonix（工程）与
      (userappdata)\Pulsonix（设置）
      本身三面零覆盖——卸载递归删连带删
      电路板工程与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Allegro') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Allegro') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Pulsonix') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Pulsonix') or
    { CircuitMakerEPLAN用户数据根精确同拒（第三百二十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\CircuitMaker（工程）、
      (userappdata)\CircuitMaker（设置）、
      Documents\EPLAN（工程）与
      (userappdata)\EPLAN（设置）
      本身三面零覆盖——卸载递归删连带删
      电路板/电气工程与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\CircuitMaker') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\CircuitMaker') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\EPLAN') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\EPLAN') or
    { LibreCADQCAD用户数据根精确同拒（第三百二十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\LibreCAD（图纸）、
      (userappdata)\LibreCAD（设置）、
      Documents\QCAD（图纸）与
      (userappdata)\QCAD（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 图纸与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\LibreCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\LibreCAD') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\QCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\QCAD') or
    { DraftSightZWCAD用户数据根精确同拒（第三百二十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\DraftSight（图纸）、
      (userappdata)\DraftSight（设置）、
      Documents\ZWCAD（图纸）与
      (userappdata)\ZWCAD（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 图纸与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\DraftSight') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\DraftSight') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\ZWCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ZWCAD') or
    { nanoCADSolidWorks用户数据根精确同拒（第三百二十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\nanoCAD（图纸）、
      (userappdata)\nanoCAD（设置）、
      Documents\SolidWorks（图纸）与
      (userappdata)\SolidWorks（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 图纸与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\nanoCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\nanoCAD') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\SolidWorks') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SolidWorks') or
    { GstarCADCAXA用户数据根精确同拒（第三百二十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\GstarCAD（图纸）、
      (userappdata)\GstarCAD（设置）、
      Documents\CAXA（图纸）与
      (userappdata)\CAXA（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 图纸与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\GstarCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GstarCAD') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\CAXA') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\CAXA') or
    { AutoCADArchiCAD用户数据根精确同拒（第三百二十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\AutoCAD（图纸）、
      (userappdata)\AutoCAD（设置）、
      Documents\ArchiCAD（图纸）与
      (userappdata)\ArchiCAD（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 图纸与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\AutoCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\AutoCAD') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\ArchiCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ArchiCAD') or
    { RhinoFusion360用户数据根精确同拒（第三百二十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Rhino（模型）、
      (userappdata)\Rhino（设置）、
      Documents\Fusion360（模型）与
      (userappdata)\Fusion360（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 模型与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Rhino') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Rhino') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Fusion360') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Fusion360') or
    { SolidEdgeInventor用户数据根精确同拒（第三百三十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\SolidEdge（模型）、
      (userappdata)\SolidEdge（设置）、
      Documents\Inventor（模型）与
      (userappdata)\Inventor（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 模型与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\SolidEdge') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SolidEdge') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Inventor') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Inventor') or
    { CATIACreo用户数据根精确同拒（第三百三十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\CATIA（模型）、
      (userappdata)\CATIA（设置）、
      Documents\Creo（模型）与
      (userappdata)\Creo（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 模型与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\CATIA') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\CATIA') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Creo') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Creo') or
    { NXZW3D用户数据根精确同拒（第三百三十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\NX（模型）、
      (userappdata)\NX（设置）、
      Documents\ZW3D（模型）与
      (userappdata)\ZW3D（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 模型与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\NX') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\NX') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\ZW3D') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ZW3D') or
    { TurboCADIronCAD用户数据根精确同拒（第三百三十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\TurboCAD（图纸）、
      (userappdata)\TurboCAD（设置）、
      Documents\IronCAD（模型）与
      (userappdata)\IronCAD（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 图纸、模型与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\TurboCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\TurboCAD') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\IronCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\IronCAD') or
    { AlibreKeyCreator用户数据根精确同拒（第三百三十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Alibre（模型）、
      (userappdata)\Alibre（设置）、
      Documents\KeyCreator（模型）与
      (userappdata)\KeyCreator（设置）
      本身三面零覆盖——卸载递归删连带删
      CAD 模型、图纸与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Alibre') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Alibre') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\KeyCreator') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\KeyCreator') or
    { MastercamGibbsCAM用户数据根精确同拒（第三百三十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Mastercam（模型）、
      (userappdata)\Mastercam（设置）、
      Documents\GibbsCAM（模型）与
      (userappdata)\GibbsCAM（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Mastercam') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Mastercam') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\GibbsCAM') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\GibbsCAM') or
    { PowerMillFeatureCAM用户数据根精确同拒（第三百三十六批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\PowerMill（模型）、
      (userappdata)\PowerMill（设置）、
      Documents\FeatureCAM（模型）与
      (userappdata)\FeatureCAM（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\PowerMill') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\PowerMill') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\FeatureCAM') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\FeatureCAM') or
    { ESPRITEdgecam用户数据根精确同拒（第三百三十七批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\ESPRIT（模型）、
      (userappdata)\ESPRIT（设置）、
      Documents\Edgecam（模型）与
      (userappdata)\Edgecam（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\ESPRIT') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ESPRIT') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Edgecam') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Edgecam') or
    { SolidCAMCAMWorks用户数据根精确同拒（第三百三十八批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\SolidCAM（模型）、
      (userappdata)\SolidCAM（设置）、
      Documents\CAMWorks（模型）与
      (userappdata)\CAMWorks（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\SolidCAM') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SolidCAM') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\CAMWorks') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\CAMWorks') or
    { hyperMILLWorkNC用户数据根精确同拒（第三百三十九批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\hyperMILL（模型）、
      (userappdata)\hyperMILL（设置）、
      Documents\WorkNC（模型）与
      (userappdata)\WorkNC（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\hyperMILL') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\hyperMILL') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\WorkNC') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\WorkNC') or
    { TebisCimatron用户数据根精确同拒（第三百四十批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Tebis（模型）、
      (userappdata)\Tebis（设置）、
      Documents\Cimatron（模型）与
      (userappdata)\Cimatron（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Tebis') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Tebis') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Cimatron') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Cimatron') or
    { VISIAlphacam用户数据根精确同拒（第三百四十一批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\VISI（模型）、
      (userappdata)\VISI（设置）、
      Documents\Alphacam（模型）与
      (userappdata)\Alphacam（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\VISI') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\VISI') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Alphacam') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Alphacam') or
    { TopSolidSURFCAM用户数据根精确同拒（第三百四十二批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\TopSolid（模型）、
      (userappdata)\TopSolid（设置）、
      Documents\SURFCAM（模型）与
      (userappdata)\SURFCAM（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\TopSolid') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\TopSolid') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\SURFCAM') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SURFCAM') or
    { SprutCAMDeskProto用户数据根精确同拒（第三百四十三批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\SprutCAM（模型）、
      (userappdata)\SprutCAM（设置）、
      Documents\DeskProto（模型）与
      (userappdata)\DeskProto（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\SprutCAM') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SprutCAM') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\DeskProto') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\DeskProto') or
    { BobCADArtCAM用户数据根精确同拒（第三百四十四批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\BobCAD（模型）、
      {userappdata}\BobCAD（设置）、
      Documents\ArtCAM（模型）与
      {userappdata}\ArtCAM（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\BobCAD') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\BobCAD') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\ArtCAM') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\ArtCAM') or
    { CarvecoSheetCAM用户数据根精确同拒（第三百四十五批 C，
      同 zip PS1 两 Assert 精确根集、NSI
      JarvisRejectSharedRootExact）：
      Documents\Carveco（模型）、
      {userappdata}\Carveco（设置）、
      Documents\SheetCAM（模型）与
      {userappdata}\SheetCAM（设置）
      本身三面零覆盖——卸载递归删连带删
      CAM 模型、刀路与设置，再无恢复。
      精确相等即危险；专用子目录照常放行。 }
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\Carveco') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\Carveco') or
    SameDir(Full, ExpandConstant('{%USERPROFILE}') +
      '\Documents\SheetCAM') or
    SameDir(Full, ExpandConstant('{userappdata}') +
      '\SheetCAM') or
    { 盘根系统托管根精确同拒（第一百四十八批 C）：见
      IsDriveRootSystemDir，托管根本身不是专用目录，
      卸载候选同剔。系统盘升级暂存根精确同拒（第一百四十九
      批 C）：同 helper 系统盘支，暂存/回滚根本身不是专用
      目录，卸载候选同剔。 }
    IsDriveRootSystemDir(Full);
end;

{ 可移动盘 / 网络盘的数据目录提示（非阻断，用户确认后仍可继续）。 }
function DriveKindHint(const Dir: String): String;
var
  Drive: String;
  Kind: Cardinal;
begin
  Result := '';
  Drive := ExtractFileDrive(Dir);
  if Drive = '' then
    Exit;
  Kind := GetDriveTypeW(Drive + '\');
  if Kind = 2 then
    Result := '这个目录在可移动磁盘（U 盘 / 移动硬盘）上：设备拔掉后贾维斯会找不到数据，无法启动。' + #13#10 +
      '建议改选本机固定磁盘上的目录。'
  else if Kind = 4 then
    Result := '这个目录在网络盘上：断网或对方关机后贾维斯会找不到数据，无法启动。' + #13#10 +
      '建议改选本机固定磁盘上的目录。';
end;

procedure InitializeWizard;
var
  Welcome: String;
  DataPageHint: String;
  CertTrustHint: String;
begin
  { UsePreviousAppDir 已把安装目录填成上一次的位置；只有全新安装才由我们替换。 }
  if (not HasPrevInstall) and ProgramFallback then
    WizardForm.DirEdit.Text := ResolvedAppDir;

  { 数据目录页：始终展示。用户能看到数据到底落在哪，也能改选。
    解析不出可用目录时预填旧默认位置（%LOCALAPPDATA%\Jarvis\data），而不是留空
    —— 留空会让很多人卡在这一页；路径必须显示出来，用户仍可自行改选。
    没有可用非系统盘时，这一页的说明必须直说「数据与备份都在 C 盘」，
    否则用户会以为安装器还会把数据放到别处。 }
  if NoNonSystemDrive then
    DataPageHint := '这台机器没有可用的非系统盘：数据与升级备份都放在 C 盘（' +
      DirForDisplay(DefaultLegacyDataDir) + '），安装会继续；建议先确认 C 盘有足够的剩余空间。'
  else
    DataPageHint := '默认 D:\JarvisData。请选择一个当前 Windows 账户可写的目录，然后点「下一步」。';
  DataDirPage := CreateInputDirPage(wpSelectDir,
    '数据目录（账号与聊天记录）',
    '数据目录与程序目录分开保存；卸载默认保留，升级/重装不会覆盖你的数据。',
    DataPageHint,
    False, '');
  DataDirPage.Add('数据目录：');
  if ResolvedDataDir <> '' then
    DataDirPage.Values[0] := ResolvedDataDir
  else
    DataDirPage.Values[0] := DefaultLegacyDataDir;

  { 首屏先回答两个最容易让人犹豫的问题：自签名怎么继续、装到哪/数据在哪。
    详细说明仍在 BEFORE-INSTALL.txt（向导会自动展示该页）。 }
  { 证书工具入口按开始菜单 opt-out 分流（第九十二批 C）：NSI 欢迎页
    明示 /NOSTARTMENU 时运行安装目录 signing 下的「信任签名证书.cmd」，
    zip PS1 完成提示亦按 -NoStartMenuShortcut 分流；本面此前两分支
    无条件指向开始菜单「测试证书工具（安装信任）」，/NOICONS 安装
    （AllowNoIcons，56C）不建组链，首屏指引指向不存在的快捷方式。 }
  if WizardNoIcons then
    CertTrustHint :=
      '如需本机信任，装完后主动运行安装目录 signing 下的「信任签名证书.cmd」'
  else
    CertTrustHint :=
      '如需本机信任，装完后主动运行开始菜单「测试证书工具（安装信任）」';
  if ResolvedDataDir <> '' then
    Welcome :=
      '本安装包使用项目自签名证书（签名者：LIUHAO GLOBAL），未由公开权威 CA 签发；首次运行 Windows 可能提示「未知发布者」或「Windows 已保护你的电脑」。' + #13#10 +
      '这是自签名证书的正常现象：点「更多信息」→「仍要运行」即可继续。安装不会自动导入签名证书、也不静默写信任存储；' + CertTrustHint + '，核对 SHA-256 指纹并明确确认后才导入当前用户存储。' + #13#10#13#10 +
      '程序装到：' + DirForDisplay(ResolvedAppDir) + #13#10 +
      '数据放在：' + DirForDisplay(ResolvedDataDir) + '（账号与聊天记录；卸载默认保留）'
  else
    Welcome :=
      '本安装包使用项目自签名证书（签名者：LIUHAO GLOBAL），未由公开权威 CA 签发；首次运行 Windows 可能提示「未知发布者」或「Windows 已保护你的电脑」。' + #13#10 +
      '这是自签名证书的正常现象：点「更多信息」→「仍要运行」即可继续。安装不会自动导入签名证书、也不静默写信任存储；' + CertTrustHint + '，核对 SHA-256 指纹并明确确认后才导入当前用户存储。' + #13#10#13#10 +
      '程序装到：' + DirForDisplay(ResolvedAppDir) + #13#10 +
      '数据目录：请在「数据目录」页确认（已预填 ' +
      DirForDisplay(DefaultLegacyDataDir) + '，可自行改选）。';
  if ProgramFallback then
    Welcome := Welcome + #13#10#13#10 +
      '因为这台机器上 D 盘不可用（不存在 / 不可写 / 是可移动盘），' +
      '程序目录已改到上面这个无需管理员权限的位置。';
  if NoNonSystemDrive then
    Welcome := Welcome + #13#10#13#10 +
      '提示：没有检测到可用的非系统盘（这台机器只有 C 盘可用）。' +
      '数据目录与升级备份都会放在 C 盘：' + DirForDisplay(ResolvedDataDir) +
      '（备份在 ' + DirForDisplay(GetBackupRoot('')) + '）。' +
      '安装会继续；建议先确认 C 盘有足够的剩余空间。';
  if NeedDataDirChoice then
    Welcome := Welcome + #13#10#13#10 +
      DataDirProblem + #13#10 +
      '「数据目录」页已预填 ' + DirForDisplay(DefaultLegacyDataDir) +
      '；请确认或改选一个可写目录，否则无法继续安装。';
  if (not NeedDataDirChoice) and (not SameDir(ResolvedDataDir, DefaultLegacyDataDir)) and
     DirExists(DefaultLegacyDataDir) and DataDirHasContent(DefaultLegacyDataDir) then
    Welcome := Welcome + #13#10#13#10 +
      '提示：检测到 C 盘旧默认位置已有数据（' + DefaultLegacyDataDir + '）。' +
      '本次仍使用上面的数据目录；如需沿用旧数据，可在「数据目录」页改成那个位置。';
  WizardForm.WelcomeLabel2.Caption := Welcome;
  { 默认高度只够两三行，这里内容更长，按行数放开高度以免被裁切。 }
  if NoNonSystemDrive then
    WizardForm.WelcomeLabel2.Height := ScaleY(280)
  else
    WizardForm.WelcomeLabel2.Height := ScaleY(220);
end;

{ 离开「目录选择」与「数据目录」页时校验，并把用户真正填的值写回全局变量。
  返回 False 会让向导停在本页，提示必须可行动（改到哪、为什么不行）。 }
function NextButtonClick(CurPageID: Integer): Boolean;
var
  Dir: String;
  Prev: String;
begin
  Result := True;
  if CurPageID = wpSelectDir then
  begin
    { 程序目录危险根向导页先拒（第一百二十五批 C，同 zip PS1/
      NSI 护栏）：盘根/系统树/数据树/用户目录根不放行到下一
      页，静默 /DIR= 由 PrepareToInstall 同判定兜底。 }
    if IsDangerousProgramDir(WizardForm.DirEdit.Text) then
    begin
      SuppressibleMsgBox('程序目录不能是盘根、系统目录或用户目录根：' + #13#10 +
        WizardForm.DirEdit.Text + #13#10#13#10 +
        '它可能是数据目录（D:\JarvisData）、盘根、系统目录或用户目录根，' +
        '覆盖升级清根与卸载会递归删除其子目录。请选一个专用目录' +
        '（默认 D:\Jarvis）。', mbError, MB_OK, IDOK);
      Result := False;
      Exit;
    end;
    ResolvedAppDir := WizardForm.DirEdit.Text;
    Exit;
  end;

  if (DataDirPage = nil) or (CurPageID <> DataDirPage.ID) then
    Exit;

  Dir := Trim(DataDirPage.Values[0]);
  if Dir = '' then
  begin
    SuppressibleMsgBox('请先选择数据目录。' + #13#10#13#10 +
      '账号与聊天记录都保存在这里；它不能为空，也默认不放 C 盘。',
      mbError, MB_OK, IDOK);
    Result := False;
    Exit;
  end;
  if IsSameOrChildDir(Dir, WizardForm.DirEdit.Text) then
  begin
    SuppressibleMsgBox('数据目录不能放在程序目录里：' + #13#10 + Dir + #13#10#13#10 +
      '卸载或升级程序目录时会连带影响数据。请选择程序目录以外的位置' +
      '（默认 D:\JarvisData）。', mbError, MB_OK, IDOK);
    Result := False;
    Exit;
  end;
  { 程序在数据内反向嵌套（第一百二十二批 C，同 zip PS1 预检双向查、
    NSI 经 PS1 -PreflightOnly 同享）：此前向导与 PrepareToInstall 只查
    数据在程序内，程序 D:\MyData\Jarvis + 数据 D:\MyData 放行装成，
    卸载删数据 DelTree 整棵数据目录连程序与卸载器本体一起删、升级
    清根在数据树内执行。两向都拒绝，零改动。 }
  if IsSameOrChildDir(WizardForm.DirEdit.Text, Dir) then
  begin
    SuppressibleMsgBox('程序目录不能放在数据目录里：' + #13#10 +
      WizardForm.DirEdit.Text + #13#10#13#10 +
      '程序目录在数据目录（' + Dir + '）里面，卸载删除数据时会连程序' +
      '一起删掉。请返回上一步把程序目录改选到数据目录以外的位置' +
      '（默认 D:\Jarvis），或把数据目录改选到程序目录以外。',
      mbError, MB_OK, IDOK);
    Result := False;
    Exit;
  end;
  if IsProtectedProgramDir(Dir) then
  begin
    SuppressibleMsgBox('数据目录不能放在 Program Files 里：' + #13#10 + Dir + #13#10#13#10 +
      '那里属于程序目录，卸载、升级或系统清理都可能删掉你的账号与记忆。' +
      '请改选一个普通数据目录（默认 D:\JarvisData）。', mbError, MB_OK, IDOK);
    Result := False;
    Exit;
  end;
  if IsDangerousDedicatedDir(Dir) then
  begin
    SuppressibleMsgBox('数据目录不能是盘根、系统目录或用户目录根：' + #13#10 + Dir + #13#10#13#10 +
      '账号与聊天记录必须放在专用目录里；放在共享根目录，卸载删除数据时会连带整棵目录。' +
      '请改选一个专用数据目录（默认 D:\JarvisData）。',
      mbError, MB_OK, IDOK);
    Result := False;
    Exit;
  end;
  if DirNameIssue(Dir) <> '' then
  begin
    SuppressibleMsgBox('这个数据目录名不可用：' + #13#10 + Dir + #13#10#13#10 +
      DirNameIssue(Dir) + #13#10 +
      '请改选一个普通目录名（不要用 CON/AUX/NUL 这类设备名，也不要以点或空格结尾）。',
      mbError, MB_OK, IDOK);
    Result := False;
    Exit;
  end;
  if Length(Dir) + 1 + DATA_REL_MAX > MAX_PATH_LIMIT then
  begin
    SuppressibleMsgBox('数据目录路径过长：' + #13#10 + Dir + #13#10#13#10 +
      '数据目录里最深的文件还要再占用 ' + IntToStr(DATA_REL_MAX) + ' 个字符，' +
      '当前总长 ' + IntToStr(Length(Dir) + 1 + DATA_REL_MAX) + ' 个字符，' +
      '超过 Windows 的 ' + IntToStr(MAX_PATH_LIMIT + 1) + ' 个字符上限，' +
      '首次启动就无法写入。' + #13#10 +
      '请改选更短的目录（例如 D:\JarvisData）。', mbError, MB_OK, IDOK);
    Result := False;
    Exit;
  end;
  if not DirCreatable(Dir) then
  begin
    SuppressibleMsgBox('这个数据目录当前不可写：' + #13#10 + Dir + #13#10#13#10 +
      '请改选一个你有写权限的目录（例如 D:\JarvisData）。' + #13#10 +
      '如果确实必须写到这里，请关闭安装器，右键安装包选择「以管理员身份运行」后重试。',
      mbError, MB_OK, IDOK);
    Result := False;
    Exit;
  end;
  if DriveKindHint(Dir) <> '' then
  begin
    if MsgBox(DriveKindHint(Dir) + #13#10#13#10 + '仍要使用这个目录吗？',
              mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDNO then
    begin
      Result := False;
      Exit;
    end;
  end;
  { 换目录的后果必须说清楚：旧目录**不会搬走也不会删除**，新目录是全新空环境。 }
  Prev := RegisteredDataDir(PrevInstallDir);
  if Prev = '' then
    Prev := CrossFaceDataDir(PrevInstallDir);
  if (Prev <> '') and (not SameDir(Prev, Dir)) and DataDirHasUserData(Prev) then
  begin
    if MsgBox('你换了一个新的数据目录：' + #13#10 + Dir + #13#10#13#10 +
              '原来的数据目录：' + #13#10 + Prev + #13#10#13#10 +
              '旧目录里的账号与数据**不会搬走，也不会被删除**；新目录是一个全新的空环境，' +
              '需要重新登录/配置。要继续吗？',
              mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDNO then
    begin
      Result := False;
      Exit;
    end;
  end
  else if (not ReuseNoticeShown) and DataDirHasUserData(Dir) then
  begin
    ReuseNoticeShown := True;
    SuppressibleMsgBox('将沿用这个目录里已有的账号：' + #13#10 + Dir + #13#10#13#10 +
      '重装后可直接用原账号登录，数据与历史都在原处。', mbInformation, MB_OK, IDOK);
  end;
  ResolvedDataDir := Dir;
end;

{ 同一 AppId 全机只有一条卸载键（HKCU\...\Uninstall\AppId_is1）：
    * Inno 的 AppId 是编译期常量，无法在运行时按安装路径生成哈希后缀，
      「每实例独立 AppId」只能在构建期固定，解决不了同机多副本；
    * 同一键被第二份安装覆盖后，InstallLocation / DataDir 都指向新副本，
      卸载任意一份都会把整条键删掉，另一份就成了「程序还在、卸载入口没了」
      的孤儿（实测：两份副本装完只剩一条键）。

  因此安装前显式检测：键里登记的安装位置存在、且与本目标目录不同 → 直接拒绝。
  同目录覆盖升级（Dir = 已登记位置）放行。 }
function IsConflictingDir(const Dir, Target: String): Boolean;
begin
  { 登记目录存在且与目标不同即冲突；互为子目录（目标在已有安装内、
    或已有安装在目标内）同样冲突——清根/卸载会连带另一份。同目录
    覆盖升级放行。 }
  Result := (Dir <> '') and DirExists(Dir) and (not SameDir(Dir, Target));
end;

function ConflictingInstallDir(const Target: String): String;
var
  Dir: String;
begin
  Result := '';
  Dir := '';
  if RegQueryStringValue(HKCU, UninstallKeyPath, 'InstallLocation', Dir) and
     IsConflictingDir(Dir, Target) then
  begin
    Result := Dir;
    Exit;
  end;
  Dir := '';
  if RegQueryStringValue(HKLM, UninstallKeyPath, 'InstallLocation', Dir) and
     IsConflictingDir(Dir, Target) then
  begin
    Result := Dir;
    Exit;
  end;
  { 跨面：NSIS（HKLM）/zip（HKCU）登记的副本同样只有一份，
    装到别处会覆盖其快捷方式/自启/卸载登记（第二十五批 C）。 }
  if IsProductAppId then
  begin
    Dir := '';
    if RegQueryStringValue(HKLM, 'Software\LIUHAO GLOBAL\Jarvis',
         'InstallDir', Dir) and IsConflictingDir(Dir, Target) then
    begin
      Result := Dir;
      Exit;
    end;
    Dir := '';
    if RegQueryStringValue(HKCU, 'Software\LIUHAO GLOBAL\Jarvis',
         'InstallDir', Dir) and IsConflictingDir(Dir, Target) then
    begin
      Result := Dir;
      Exit;
    end;
    { NSIS 面 HKLM Uninstall\Jarvis 登记同查（第四十三批 C）：
      LIUHAO 登记已失而卸载键仍指向另一份现存副本时，第二份
      安装会覆盖其卸载入口致孤儿。 }
    Dir := '';
    if RegQueryStringValue(HKLM,
         'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
         'InstallLocation', Dir) and IsConflictingDir(Dir, Target) then
    begin
      Result := Dir;
      Exit;
    end;
    { 旧 32 位视图登记同查（第七十七批 C）：旧 NSI 装的 HKLM
      登记只在 WOW6432Node，只查原生视图会漏掉那份现存副本、
      装出第二份。 }
    Dir := '';
    if RegQueryStringValue(HKLM32, 'Software\LIUHAO GLOBAL\Jarvis',
         'InstallDir', Dir) and IsConflictingDir(Dir, Target) then
    begin
      Result := Dir;
      Exit;
    end;
    Dir := '';
    if RegQueryStringValue(HKLM32,
         'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
         'InstallLocation', Dir) and IsConflictingDir(Dir, Target) then
      Result := Dir;
  end;
end;

{ 降级守卫（第二十八批 C，与 Install-Jarvis.ps1 Assert-NotDowngrade
  同口径）：升级管理器降级须显式 --allow-same-or-downgrade 并做数据
  形态兼容降级（src/upgrade/compat.py），安装包覆盖却不查版本——拿
  旧 Setup 覆盖新版会静默把程序降回去、数据形态留在新版。已装版本
  以程序目录 src\version.py 的 APP_VERSION 为准（与
  src/upgrade/versioning.py 同一真源）；树残缺读不到时回退登记
  Version/DisplayVersion（登记目录须指向本目标才认，跨面登记只对
  产品 AppId 生效）。版本串无法解析时返回 -2 不误拦修复重装。 }
function VersionSegmentAt(const V: String; var PosIdx: Integer;
  var Ok: Boolean): Integer;
begin
  Result := 0;
  Ok := True;
  if PosIdx > Length(V) then
    Exit;
  if (V[PosIdx] < '0') or (V[PosIdx] > '9') then
  begin
    Ok := False;
    Exit;
  end;
  while (PosIdx <= Length(V)) and (V[PosIdx] >= '0') and (V[PosIdx] <= '9') do
  begin
    { 段溢出守卫（第四十七批 C，同 PS1 Compare-AppVersion）：
      超 32 位段此前回绕负数误判降级，一律无法解析不误拦。 }
    if (Result > 214748364) or
       ((Result = 214748364) and (StrToInt(V[PosIdx]) > 7)) then
    begin
      Ok := False;
      Exit;
    end;
    Result := Result * 10 + StrToInt(V[PosIdx]);
    Inc(PosIdx);
  end;
  if PosIdx <= Length(V) then
  begin
    if V[PosIdx] = '.' then
      Inc(PosIdx)
    else
      Ok := False;
  end;
end;

function CompareAppVersion(const Left, Right: String): Integer;
var
  LI, RI, I, LV, RV: Integer;
  LOk, ROk: Boolean;
begin
  Result := 0;
  { 空串/尾点严格拒绝（第四十七批 C，同 PS1 严格全匹配）：
    此前 '' 当 0.0.0.0、'2.0.' 当 2.0.0，与 zip 面不一致。 }
  if (Length(Left) = 0) or (Length(Right) = 0) or
     (Left[Length(Left)] = '.') or (Right[Length(Right)] = '.') then
  begin
    Result := -2;
    Exit;
  end;
  LI := 1;
  RI := 1;
  for I := 0 to 3 do
  begin
    LV := VersionSegmentAt(Left, LI, LOk);
    RV := VersionSegmentAt(Right, RI, ROk);
    if (not LOk) or (not ROk) then
    begin
      Result := -2;
      Exit;
    end;
    if (Result = 0) and (LV > RV) then
      Result := 1
    else if (Result = 0) and (LV < RV) then
      Result := -1;
  end;
  if (LI <= Length(Left)) or (RI <= Length(Right)) then
    Result := -2;
end;

{ 数字版号派生（第八十六批 C）：三面卸载登记此前只有文字
  DisplayVersion，都不写 Windows Installer 登记标配的数字
  VersionMajor/VersionMinor，winget/Intune/SCCM 按数字版号
  做清单检测读不到；63C 同步只刷 DisplayVersion，换面覆盖
  升级还会留数字版号陈旧。主/次号从 (#AppVersion) 经既有
  溢出守卫段解析派生（绝不写死），解析不了返回 False、
  同步跳过不写假数字。本面 _is1 蜂巢由下方同目录同步一并
  写（同目录守卫内），不依赖 Inno 本体是否自写这两值。 }
function AppVersionMajorMinor(var Major, Minor: Integer): Boolean;
var
  PosIdx: Integer;
  Ok: Boolean;
begin
  Major := 0;
  Minor := 0;
  Result := CompareAppVersion('{#AppVersion}', '{#AppVersion}') = 0;
  if not Result then
    Exit;
  PosIdx := 1;
  Major := VersionSegmentAt('{#AppVersion}', PosIdx, Ok);
  Result := Ok;
  if not Result then
    Exit;
  Minor := VersionSegmentAt('{#AppVersion}', PosIdx, Ok);
  Result := Ok;
end;

function RegisteredVersionFor(const Target: String; RootKey: Integer;
  const KeyPath, DirValue, VersionValue: String): String;
var
  Dir, Ver: String;
begin
  Result := '';
  Dir := '';
  Ver := '';
  if RegQueryStringValue(RootKey, KeyPath, DirValue, Dir) and
     (Dir <> '') and SameDir(Dir, Target) and
     RegQueryStringValue(RootKey, KeyPath, VersionValue, Ver) then
    Result := Ver;
end;

function InstalledAppVersion(const Target: String): String;
var
  RawAnsi: AnsiString;
  Raw, Rest, Quote: String;
  P, Q: Integer;
begin
  Result := '';
  if LoadStringFromFile(Target + '\src\version.py', RawAnsi) then
  begin
    Raw := String(RawAnsi);
    { 行锚（第四十九批 C，同 PS1/Python versioning
      ^APP_VERSION）：此前裸 Pos 命中注释/docstring 里先提及
      的 APP_VERSION 即误读已装版本，降级守卫误判；单双引号
      同收（versioning 口径）。 }
    P := Pos(Chr(10) + 'APP_VERSION', Raw);
    if P > 0 then
      Inc(P)
    else if Copy(Raw, 1, 11) = 'APP_VERSION' then
      P := 1;
    if P > 0 then
    begin
      Rest := Copy(Raw, P + 11, Length(Raw));
      P := 1;
      while (P <= Length(Rest)) and
            ((Rest[P] = ' ') or (Rest[P] = #9)) do
        Inc(P);
      if (P <= Length(Rest)) and (Rest[P] = '=') then
      begin
        Inc(P);
        while (P <= Length(Rest)) and
              ((Rest[P] = ' ') or (Rest[P] = #9)) do
          Inc(P);
        if (P <= Length(Rest)) and
           ((Rest[P] = '"') or (Rest[P] = '''')) then
        begin
          Quote := Rest[P];
          Rest := Copy(Rest, P + 1, Length(Rest));
          Q := Pos(Quote, Rest);
          if Q > 1 then
            Result := Copy(Rest, 1, Q - 1);
        end;
      end;
    end;
  end;
  if Result <> '' then
    Exit;
  Result := RegisteredVersionFor(Target, HKCU, UninstallKeyPath,
    'InstallLocation', 'DisplayVersion');
  if Result = '' then
    Result := RegisteredVersionFor(Target, HKLM, UninstallKeyPath,
      'InstallLocation', 'DisplayVersion');
  if (Result = '') and IsProductAppId then
  begin
    Result := RegisteredVersionFor(Target, HKLM,
      'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
      'InstallLocation', 'DisplayVersion');
    if Result = '' then
      Result := RegisteredVersionFor(Target, HKLM,
        'Software\LIUHAO GLOBAL\Jarvis', 'InstallDir', 'Version');
    if Result = '' then
      Result := RegisteredVersionFor(Target, HKCU,
        'Software\LIUHAO GLOBAL\Jarvis', 'InstallDir', 'Version');
  end;
end;

{ 安装开始前的最后一道关：目录不可写 / 空间不足都给中文、可行动的提示，
  避免装到一半才弹出 “CreateFile failed; code 5（拒绝访问）”。 }
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Dir: String;
  Conflict: String;
  FreeMB: Int64;
  Deepest: Integer;
  Issue: String;
  BackupRoot, BackupOverride: String;
  StopCode: Integer;
  InstalledVersion: String;
begin
  Result := '';
  Dir := WizardForm.DirEdit.Text;
  if Dir = '' then
    Exit;

  { 程序目录危险根预检（第一百二十五批 C，同 zip PS1
    Assert-SafeInstallDir、NSI JarvisGuardInstDir）：向导目录页
    已先拒，静默 /DIR= 不走向导页，这里是最后一道防线，停服/
    清根/复制前零改动拒绝。旧版已装进危险根的同目录覆盖同样
    拒绝（另两面同口径），须先卸载再装到专用目录。 }
  if IsDangerousProgramDir(Dir) then
  begin
    Result := '程序目录不能是盘根、系统目录或用户目录根：' + #13#10 + Dir + #13#10#13#10 +
      '它可能是数据目录（D:\JarvisData）、盘根、系统目录或用户目录根，' +
      '覆盖升级清根与卸载会递归删除其子目录。没有写入任何文件。' + #13#10 +
      '请选一个专用目录（默认 D:\Jarvis）；静默安装请用 /DIR 指定专用程序目录。' +
      '若旧版已装在这个位置，请先卸载旧版再安装到专用目录。';
    Exit;
  end;

  { P1：同机第二份安装会与现有副本共用同一条卸载键，卸载任一份都会把键删掉，
    另一份变孤儿。这里在写盘前阻断；同目录覆盖升级放行。
    PrepareToInstall 在交互与静默（/SILENT、/VERYSILENT）安装下都会调用，
    所以这是唯一需要设防的入口。 }
  Conflict := ConflictingInstallDir(Dir);
  if Conflict <> '' then
  begin
    Result := '这台机器上已经安装了贾维斯：' + #13#10 + Conflict + #13#10#13#10 +
      '同一台机器上只能有一份副本（不论上次用哪个安装包装的）。' +
      '再装到别的目录会覆盖快捷方式/自启/卸载登记：以后卸载任意一份，另一份就会失去卸载入口' +
      '（程序文件还在，但「应用和功能」里找不到）。' + #13#10#13#10 +
      '请二选一：' + #13#10 +
      '  1) 升级 / 修复：把程序目录改回上面的路径，再点「下一步」；' + #13#10 +
      '  2) 换位置：先卸载现有副本，再安装到 ' + Dir + '。';
    Exit;
  end;

  { 降级守卫（第二十八批 C）：已装版本比本包新即拒绝，零改动；
    同版修复与升级放行。静默安装同样走 PrepareToInstall。 }
  InstalledVersion := InstalledAppVersion(Dir);
  if (InstalledVersion <> '') and
     (CompareAppVersion(InstalledVersion, '{#AppVersion}') = 1) then
  begin
    Result := '不能降级安装：这台机器上已装的贾维斯是 ' + InstalledVersion +
      '，比本安装包的 {#AppVersion} 更新。' + #13#10#13#10 +
      '直接用旧安装包覆盖会把程序降回去、数据形态却留在新版，' +
      '旧代码读新数据可能损坏或无法启动。没有写入任何文件。' + #13#10#13#10 +
      '请改用 ' + InstalledVersion + ' 或更新的安装包升级/修复；' +
      '确需回退旧版，请在控制台里用升级回滚（带数据兼容降级），' +
      '不要直接覆盖旧安装包。';
    Exit;
  end;

  { 备份根不能默认落在系统盘：D 盘不可用、数据目录回退到 C 盘时，默认推导会
    得到 C:\JarvisBackups，等于把「不占 C 盘」的要求落空。此时明确拒绝并给出
    可行动的处置，而不是装完才让用户发现备份在 C 盘。
    例外：整机没有任何可用非系统盘（NoNonSystemDrive）时，数据与备份按设计
    一起放在 C 盘，这条拦截不适用，只补日志。 }
  BackupOverride := Trim(ExpandConstant('{param:BACKUPS|}'));
  BackupRoot := GetBackupRoot('');

  { Fail-closed：数据目录解析不出盘符时（ResolvedDataDir 为空、或不是绝对路径），
    备份根会退化成没有盘符的 \JarvisBackups。此时 ExtractFileDrive 取到空串，
    与系统盘符不相等，下面那条「落在系统盘」的判定会**放行**，并把这个坏值写进
    HKCU\Environment\JARVIS_UPGRADE_BACKUP_ROOT——静默安装最容易走到这里。
    宁可拒绝安装，也不写坏值。 }
  if (BackupOverride = '') and (ExtractFileDrive(BackupRoot) = '') then
  begin
    Result := '备份目录无法确定，安装已停止（没有写入任何文件）。' + #13#10#13#10 +
      '原因：数据目录没有解析出一个可用的盘符（本次解析结果为空' +
      '，或不是带盘符的绝对路径），安装器无法据此推导备份根。' + #13#10#13#10 +
      '请这样做：' + #13#10 +
      '  1) 点「上一步」回到「数据目录」页，把数据目录改到 D 盘（例如 D:\JarvisData），' +
      '再点「下一步」重试；' + #13#10 +
      '  2) 如果这台机器确实没有 D 盘，请改选其它非系统盘上的目录。' + #13#10#13#10 +
      '（仅在使用命令行安装时才需要下列参数，界面安装可忽略：' +
      '安装包加 /DATA=D:\JarvisData /BACKUPS=D:\JarvisBackups）';
    Exit;
  end;

  if (BackupOverride = '') and NoNonSystemDrive then
    Log('没有可用的非系统盘：备份根 ' + BackupRoot + ' 与数据目录 ' +
        DirForDisplay(ResolvedDataDir) + ' 都在系统盘，按「无盘可选」场景继续安装。');

  if (BackupOverride = '') and (not NoNonSystemDrive) and
     (CompareText(ExtractFileDrive(BackupRoot), ExtractFileDrive(ExpandConstant('{sd}'))) = 0) then
  begin
    Result := '备份目录默认会落在系统盘，安装已停止（没有写入任何文件）。' + #13#10#13#10 +
      '备份根会放在 ' + BackupRoot + '，因为当前数据目录是 ' +
      DirForDisplay(ResolvedDataDir) + '，安装器按「数据目录所在盘」推导备份根，' +
      '结果落在系统盘（' + ExpandConstant('{sd}') + '）。本产品要求备份不占 C 盘。' + #13#10#13#10 +
      '请这样做：点「上一步」回到「数据目录」页，把数据目录改到非系统盘' +
      '（例如 D:\JarvisData），再点「下一步」重试。' + #13#10#13#10 +
      '（仅在使用命令行安装时才需要下列参数，界面安装可忽略：' +
      '安装包加 /DATA=D:\JarvisData /BACKUPS=D:\JarvisBackups）';
    Exit;
  end;

  { 备份根预检（第一百二十一批 C，同 zip PS1 预检、NSI 经 PS1
    -PreflightOnly 同享）：此前本面只查默认推导落系统盘/无盘符，
    显式 /BACKUPS= 非空即绕过无盘符 fail-closed，备份根保留设备
    名/尾点尾空格、相对路径、不可写全不查——停服后 [Dirs] 建
    目录才失败时 InstallDelete 清根已执行（半装），相对值更原样
    写进 HKCU\Environment，升级时按当时 cwd 解析。显式/盖章/推导
    三来源同查：绝对路径（带盘符或 UNC）、目录名可用、最近已
    存在祖先可写；拒绝时尚未停服、未改动任何文件。 }
  if ExtractFileDrive(BackupRoot) = '' then
  begin
    Result := '备份目录不可用：' + BackupRoot + #13#10#13#10 +
      '备份目录必须是带盘符的绝对路径（例如 D:\JarvisBackups），' +
      '相对路径会在自动升级时按当时的工作目录解析，备份会落到' +
      '意想不到的位置。没有写入任何文件。' + #13#10 +
      '请用 /BACKUPS=D:\JarvisBackups 指定绝对路径后重试。';
    Exit;
  end;
  Issue := DirNameIssue(BackupRoot);
  if Issue <> '' then
  begin
    Result := '备份目录不可用：' + BackupRoot + #13#10#13#10 + Issue + #13#10 +
      '没有写入任何文件。请用 /BACKUPS=D:\JarvisBackups ' +
      '改选一个普通目录名后重试。';
    Exit;
  end;
  if IsDangerousDedicatedDir(BackupRoot) then
  begin
    Result := '备份目录不能是盘根、系统目录或用户目录根：' + BackupRoot + #13#10#13#10 +
      '升级备份必须放在专用目录里，备份保留清理只管理这棵树。没有写入任何文件。' +
      '请用 /BACKUPS=D:\JarvisBackups 改选一个专用备份目录后重试。';
    Exit;
  end;
  if not DirCreatable(BackupRoot) then
  begin
    Result := '备份目录不可写：' + BackupRoot + #13#10#13#10 +
      '自动升级的备份要写到这里，装完才发现写不进去就等于没有' +
      '备份。没有写入任何文件。' + #13#10 +
      '请用 /BACKUPS=D:\JarvisBackups 改选一个你有写权限的' +
      '目录后重试，或右键安装包选择「以管理员身份运行」。';
    Exit;
  end;

  { MAX_PATH 预检必须在复制文件之前：安装包内最深的文件路径 = 目录 + 相对路径，
    一旦超过 259，安装会在中途失败（用户看到的是半装状态）。

    实测（Inno Setup 6.7.1）：即使把 Windows 的 LongPathsEnabled 打开，安装器
    自身仍会以 "The folder name or path is too long" 拒绝 >260 的目标目录，复制
    阶段也会失败。所以这里不能按 LongPathsEnabled 放行——预检是唯一能保证
    "要么装成功、要么明确拒绝" 的关口。 }
  if MAX_PAYLOAD_REL > 0 then
  begin
    Deepest := Length(Dir) + 1 + MAX_PAYLOAD_REL;
    if Deepest > MAX_PATH_LIMIT then
    begin
      Result := '安装路径过长：' + Dir + #13#10#13#10 +
        '本安装包内有文件路径需要 ' + IntToStr(MAX_PAYLOAD_REL) + ' 个字符，' +
        '加上当前目录后总长 ' + IntToStr(Deepest) + ' 个字符，已超过 Windows 的 ' +
        IntToStr(MAX_PATH_LIMIT + 1) + ' 个字符上限，安装会在中途失败。' + #13#10 +
        '（安装器不支持长路径，即使系统已打开 LongPathsEnabled 也一样。）' + #13#10 +
        '请改选更短的目录（例如 D:\Jarvis，或 ' +
        ExpandConstant('{localappdata}') + '\Programs\Jarvis）。';
      Exit;
    end;
  end;

  { 保留设备名 / 尾点尾空格 / 非法字符：Win32 会静默改名或报英文错误，必须在这里用中文拒绝。 }
  Issue := DirNameIssue(Dir);
  if Issue <> '' then
  begin
    Result := '安装路径不可用：' + Dir + #13#10#13#10 + Issue + #13#10 +
      '请改选一个普通目录名（例如 D:\Jarvis）。';
    Exit;
  end;

  if not DirCreatable(Dir) then
  begin
    Result := '安装目录不可写：' + Dir + #13#10#13#10 +
      '请改选一个你有写权限的目录。默认是 D:\Jarvis；如果没有 D 盘，' +
      '安装器会自动改用 ' + ExpandConstant('{localappdata}') + '\Programs\Jarvis。' + #13#10 +
      '如果必须装到这个位置，请关闭安装器，右键安装包选择「以管理员身份运行」。';
    Exit;
  end;

  { 数据目录同样要提前探测：它不在程序目录下面，WizardForm 的目录页也
    校验不到；父目录只读时这里先给出中文提示，避免装到一半才报 "拒绝访问"。
    静默安装（/SILENT）不会经过 NextButtonClick，这里是最后一道防线。 }
  if ResolvedDataDir = '' then
  begin
    Result := '没有可用的数据目录，安装已停止。' + #13#10#13#10 +
      DataDirProblem + #13#10 +
      '请重新运行安装包，在「数据目录」页选择一个可写目录；静默安装请加参数' + #13#10 +
      '/DATA="D:\JarvisData"（或其它可写目录）。' + #13#10 +
      '安装器不会自行把数据回退到 C 盘。';
    Exit;
  end;

  if IsSameOrChildDir(ResolvedDataDir, Dir) then
  begin
    Result := '数据目录不能放在程序目录里：' + #13#10 + ResolvedDataDir + #13#10#13#10 +
      '卸载或升级程序目录时会连带影响数据。' + #13#10 +
      '静默安装请用 /DATA 指定程序目录以外的位置（默认 D:\JarvisData）。';
    Exit;
  end;

  { 程序在数据内反向嵌套（第一百二十二批 C，同向导数据页与 zip PS1
    预检双向查、NSI 经 PS1 -PreflightOnly 同享）：静默 /DIR 在 /DATA
    里面此前放行装成，卸载删数据连程序与卸载器本体一起删。停服/
    清根/复制前零改动拒绝。 }
  if IsSameOrChildDir(Dir, ResolvedDataDir) then
  begin
    Result := '程序目录不能放在数据目录里：' + #13#10 + Dir + #13#10#13#10 +
      '程序目录在数据目录（' + ResolvedDataDir + '）里面，卸载删除数据时' +
      '会连程序一起删掉，升级清根也在数据树内执行。没有写入任何文件。' + #13#10 +
      '请把程序目录改选到数据目录以外的位置（默认 D:\Jarvis）；' +
      '静默安装请用 /DIR 指定数据目录以外的专用程序目录。';
    Exit;
  end;

  { 备份根与程序/数据双向嵌套（第一百二十三批 C，同 zip PS1 预检
    四向查、NSI 经 PS1 -PreflightOnly 同享）：此前只查程序/数据
    互嵌（122C）与备份根名/可写（121C），/BACKUPS= 落在程序/
    数据树内放行装成，卸载删程序树/删数据 DelTree 连升级备份
    一起删；程序/数据落在备份根内（如数据在推导根
    D:\JarvisBackups 下面）则活树在备份保留管理树内。四向都在
    停服/清根/复制前零改动拒绝。 }
  if IsSameOrChildDir(BackupRoot, Dir) then
  begin
    Result := '备份目录不能放在程序目录里：' + #13#10 + BackupRoot + #13#10#13#10 +
      '备份目录在程序目录（' + Dir + '）里面，卸载或升级清理程序' +
      '目录时会连备份一起删掉。没有写入任何文件。' + #13#10 +
      '请用 /BACKUPS=D:\JarvisBackups 把备份目录改选到程序目录以外。';
    Exit;
  end;
  if IsSameOrChildDir(BackupRoot, ResolvedDataDir) then
  begin
    Result := '备份目录不能放在数据目录里：' + #13#10 + BackupRoot + #13#10#13#10 +
      '备份目录在数据目录（' + ResolvedDataDir + '）里面，卸载删除' +
      '数据时会连备份一起删掉。没有写入任何文件。' + #13#10 +
      '请用 /BACKUPS=D:\JarvisBackups 把备份目录改选到数据目录以外。';
    Exit;
  end;
  if IsSameOrChildDir(Dir, BackupRoot) then
  begin
    Result := '程序目录不能放在备份目录里：' + #13#10 + Dir + #13#10#13#10 +
      '程序目录在备份目录（' + BackupRoot + '）里面。没有写入任何文件。' + #13#10 +
      '请把程序目录改选到备份目录以外的位置（默认 D:\Jarvis）；' +
      '静默安装请用 /DIR 指定专用程序目录，或用 /BACKUPS 改选备份目录。';
    Exit;
  end;
  if IsSameOrChildDir(ResolvedDataDir, BackupRoot) then
  begin
    Result := '数据目录不能放在备份目录里：' + #13#10 + ResolvedDataDir + #13#10#13#10 +
      '数据目录在备份目录（' + BackupRoot + '）里面。没有写入任何文件。' + #13#10 +
      '请把数据目录改选到备份目录以外的位置（默认 D:\JarvisData）；' +
      '静默安装请用 /DATA 指定数据目录，或用 /BACKUPS 改选备份目录。';
    Exit;
  end;

  if IsProtectedProgramDir(ResolvedDataDir) then
  begin
    Result := '数据目录不能放在 Program Files 里：' + ResolvedDataDir + #13#10#13#10 +
      '那里属于程序目录，卸载、升级或系统清理都可能删掉你的账号与记忆。' + #13#10 +
      '请返回上一步改选一个普通数据目录（默认 D:\JarvisData）；' +
      '静默安装请用 /DATA="D:\JarvisData" 指定。';
    Exit;
  end;

  if IsDangerousDedicatedDir(ResolvedDataDir) then
  begin
    Result := '数据目录不能是盘根、系统目录或用户目录根：' + ResolvedDataDir + #13#10#13#10 +
      '账号与聊天记录必须放在专用目录里；放在共享根目录，卸载删除数据时会连带整棵目录。' +
      '没有写入任何文件。请返回上一步改选一个专用数据目录（默认 D:\JarvisData）；' +
      '静默安装请用 /DATA="D:\JarvisData" 指定。';
    Exit;
  end;
  if not DirCreatable(ResolvedDataDir) then
  begin
    Result := '数据目录不可写：' + ResolvedDataDir + #13#10#13#10 +
      '数据目录不在程序目录里（账号与聊天记录都在这里）。' + #13#10 +
      '请返回上一步，在「数据目录」页改选一个你能写入的位置（默认 D:\JarvisData）；' +
      '静默安装时用 /DATA="D:\JarvisData" 指定。' + #13#10 +
      '如果必须写到受保护位置，请右键安装包选择「以管理员身份运行」。';
    Exit;
  end;

  { 数据目录的保留名 / 尾点尾空格 / 长度：静默安装走不到向导页的校验，
    这里必须再查一遍，否则会在首次启动时才暴露（且提示只有英文系统错误）。 }
  Issue := DirNameIssue(ResolvedDataDir);
  if Issue <> '' then
  begin
    Result := '数据目录不可用：' + ResolvedDataDir + #13#10#13#10 + Issue + #13#10 +
      '请返回上一步，在「数据目录」页改选一个普通目录名；' +
      '静默安装请用 /DATA="D:\JarvisData" 指定。';
    Exit;
  end;

  if Length(ResolvedDataDir) + 1 + DATA_REL_MAX > MAX_PATH_LIMIT then
  begin
    Result := '数据目录路径过长：' + ResolvedDataDir + #13#10#13#10 +
      '数据目录里最深的文件还要再占用 ' + IntToStr(DATA_REL_MAX) + ' 个字符，' +
      '当前总长 ' + IntToStr(Length(ResolvedDataDir) + 1 + DATA_REL_MAX) + ' 个字符，' +
      '超过 Windows 的 ' + IntToStr(MAX_PATH_LIMIT + 1) + ' 个字符上限，首次启动就无法写入。' + #13#10 +
      '请返回上一步改选更短的数据目录（默认 D:\JarvisData）；' +
      '静默安装请用 /DATA="D:\JarvisData" 指定。';
    Exit;
  end;

  FreeMB := DriveFreeMB(Dir);
  if (FreeMB >= 0) and (FreeMB < NEEDED_MB) then
  begin
    Result := '磁盘空间不足：安装大约需要 ' + IntToStr(NEEDED_MB) + ' MB，' +
      '所选目录所在盘当前只剩 ' + IntToStr(FreeMB) + ' MB。' + #13#10#13#10 +
      '请清理空间或改选其他目录后重试。';
    Exit;
  end;

  { 数据盘也要查：程序装得下、数据盘满了同样会在首启建库时失败。
    这一步在复制文件之前，避免"安装成功、首启失败"的半成品状态。 }
  FreeMB := DriveFreeMB(ResolvedDataDir);
  if (FreeMB >= 0) and (FreeMB < NEEDED_DATA_MB) then
  begin
    Result := '数据目录所在磁盘空间不足：首次启动建库至少需要 ' +
      IntToStr(NEEDED_DATA_MB) + ' MB，' + ResolvedDataDir +
      ' 所在盘当前只剩 ' + IntToStr(FreeMB) + ' MB。' + #13#10#13#10 +
      '请清理该盘空间，或返回上一步在「数据目录」页改选其他磁盘；' +
      '静默安装请用 /DATA="D:\JarvisData" 指定。';
    Exit;
  end;

  { 覆盖升级先停服（第二十三批 C）：全部校验通过后、写盘前，用已装
    runtime 停掉正在运行的 Jarvis（托盘/网关 + 钉版 node sidecar +
    Go 引擎，src/desktop/stop.py 精确匹配、幂等）。CloseApplications
    只对将被替换的文件走 Restart Manager，InstallDelete 整根清
    sidecar/go-engine/runtime-node 时孤儿 node.exe/go 二进制锁根
    不在其保证内。首装无旧 runtime 跳过；停不干净返回错误串中止
    （尚未写入任何文件），不带锁硬清。 }
  if FileExists(Dir + '\runtime\python.exe') then
  begin
    if (not Exec(Dir + '\runtime\python.exe',
            '-m src.desktop stop --root "' + Dir + '" --timeout 10',
            Dir, SW_HIDE, ewWaitUntilTerminated, StopCode)) or
       (StopCode <> 0) then
    begin
      Result := '安装已停止：正在运行的贾维斯未能停干净，继续覆盖升级会撞锁半装。' + #13#10#13#10 +
        '没有写入任何文件。请先退出托盘图标里的贾维斯，再重新运行安装包。';
      Exit;
    end;
  end;
end;

procedure CurPageChanged(CurPageID: Integer);
var
  Lines: TStrings;
begin
  if CurPageID = wpReady then
  begin
    Lines := WizardForm.ReadyMemo.Lines;
    { 这一页的「数据目录」只写一行：需要用户选择过的场景，说明来源是那一页，
      避免在 Ready 页出现一条空的「数据目录：」（用户会以为路径丢了）。 }
    if NoNonSystemDrive then
      Lines.Insert(0, '备份目录：' + DirForDisplay(GetBackupRoot('')) +
        '（本机没有可用的非系统盘，备份与数据同在 C 盘）');
    if NeedDataDirChoice then
      Lines.Insert(0, '数据目录：' + DirForDisplay(ResolvedDataDir) +
        '（在「数据目录」页确认/选择）')
    else
      Lines.Insert(0, '数据目录：' + DirForDisplay(ResolvedDataDir) +
        '（账号与聊天记录都在这里；卸载默认保留）');
    if ProgramFallback then
      Lines.Insert(0, '程序目录：' + DirForDisplay(ResolvedAppDir) +
        '（因为 D 盘不可用，已改到不需要管理员权限的位置）')
    else
      Lines.Insert(0, '程序目录：' + DirForDisplay(ResolvedAppDir));
  end;
end;


{ 开始菜单顶层链创建门（第九十一批 C）：/NOICONS 不建；
  /GROUP=<他名> 的验收隔离安装不碰真实顶层链。 }
function StartMenuTopLinkWanted: Boolean;
begin
  Result := (not WizardNoIcons) and (WizardGroupValue = 'Jarvis');
end;

{ postinstall 拉起门（第六十五批 C）：核对失败不拉起损坏的树。 }
function InstallVerifyPassed: Boolean;
begin
  Result := not InstallVerifyFailed;
end;

{ 核对失败的非零退出码（第六十五批 C）：Inno 标准码 0-8 之外取 9；
  只在安装跑完且本应返回 0 时被调用，静默部署据此判失败，
  同 NSI Abort / zip PS1 throw 的显性失败口径。 }
function GetCustomSetupExitCode: Integer;
begin
  if InstallVerifyFailed then
    Result := 9
  else
    Result := 0;
end;

{ 装后必备文件核对（第二十批 C）：与 diagnostics.py
  _INSTALL_REQUIRED_ENTRIES 单一清单逐项一致（NSI/PS1/stage 同口径，
  tests/test_installer_required_files.py 钉住五面）。杀毒软件隔离
  node.exe / Go 引擎二进制等文件时，Inno 复制本身不报错——装后逐项
  核对并明确提示，避免用户装完才发现双引擎 fail-closed 不可用。
  第六十五批 C 补哈希与失败语义：此前只验存在、弹窗后仍退出 0
  并可拉起损坏的树，静默部署报成功；NSI 面缺件 Abort、收尾 PS1
  与 zip 面按 install-manifest.json 逐项 SHA256 比对后 throw。
  本面同读随包清单（schema/算法/覆盖/重复/64 位十六进制同 PS1
  Test-RequiredFileHashes 口径），用 Inno 原生 GetSHA256OfFile
  逐项比对；任一问题置 InstallVerifyFailed（非零退出 + 不拉起）。
  清单为打包生成的固定 JSON 形态（indent 2），按条目文本定位；
  条目缺 sha256 时取到下一条目的值也只会比对不符，fail-closed。 }
procedure CheckRequiredFiles;
var
  RequiredFiles: TArrayOfString;
  Problems: String;
  ManifestAnsi: AnsiString;
  Manifest: String;
  ManifestOk: Boolean;
  RelSlash: String;
  RelPath: String;
  Needle: String;
  Rest: String;
  Expected: String;
  Actual: String;
  I, J, P, Q: Integer;
begin
  { ; REQUIRED-FILES-CHECK-BEGIN }
  SetArrayLength(RequiredFiles, 35);
  RequiredFiles[0] := 'src\__init__.py';
  RequiredFiles[1] := 'src\gateway\__init__.py';
  RequiredFiles[2] := 'src\desktop\__init__.py';
  RequiredFiles[3] := 'config\logging.yaml';
  RequiredFiles[4] := 'Jarvis.bat';
  RequiredFiles[5] := 'runtime\python.exe';
  RequiredFiles[6] := 'runtime\pythonw.exe';
  RequiredFiles[7] := 'scripts\jarvis_desktop.py';
  RequiredFiles[8] := 'ui2-workbench\index.html';
  RequiredFiles[9] := 'START-HERE.txt';
  RequiredFiles[10] := 'sidecar\src\server.ts';
  RequiredFiles[11] := 'go-engine\bin\jarvis-go-engine.exe';
  RequiredFiles[12] := 'runtime-node\node.exe';
  RequiredFiles[13] := 'runtime-node\LICENSE';
  RequiredFiles[14] := 'packaging\dual-engine-manifest.json';
  RequiredFiles[15] := 'compliance\DUAL-ENGINE-SBOM.json';
  RequiredFiles[16] := 'runtime-restic\restic.exe';
  RequiredFiles[17] := 'runtime-restic\LICENSE';
  RequiredFiles[18] := 'packaging\restic-manifest.json';
  RequiredFiles[19] := 'src\integrations\activepieces\runtime\node_modules\@activepieces\piece-http\package.json';
  RequiredFiles[20] := 'src\integrations\activepieces\runtime\runner.cjs';
  RequiredFiles[21] := 'packaging\activepieces-manifest.json';
  RequiredFiles[22] := 'runtime-agent-desktop\agent-desktop.exe';
  RequiredFiles[23] := 'runtime-agent-desktop\LICENSE';
  RequiredFiles[24] := 'packaging\agent-desktop-manifest.json';
  RequiredFiles[25] := 'assets\jarvis.ico';
  RequiredFiles[26] := 'ui2-workbench\manifest.webmanifest';
  RequiredFiles[27] := 'ui2-workbench\icons\icon-192.png';
  RequiredFiles[28] := 'ui2-workbench\icons\icon-512.png';
  RequiredFiles[29] := 'src\desktop\assets\xiaotie.ico';
  RequiredFiles[30] := 'src\desktop\assets\tray\idle.ico';
  RequiredFiles[31] := 'src\desktop\assets\tray\working.ico';
  RequiredFiles[32] := 'src\desktop\assets\tray\waiting.ico';
  RequiredFiles[33] := 'src\desktop\assets\tray\error.ico';
  RequiredFiles[34] := 'src\desktop\assets\tray\stopped.ico';
  { ; REQUIRED-FILES-CHECK-END }
  Problems := '';
  Manifest := '';
  ManifestOk := LoadStringFromFile(
    ExpandConstant('{app}') + '\install-manifest.json', ManifestAnsi);
  if ManifestOk then
    Manifest := String(ManifestAnsi);
  if not ManifestOk then
  begin
    Log('安装哈希清单缺失：install-manifest.json 不在安装目录');
    Problems := 'install-manifest.json（安装哈希清单缺失）';
  end
  else if Pos('"schema": "jarvis.install-manifest/1"', Manifest) = 0 then
  begin
    Log('安装哈希清单损坏：schema 不是 jarvis.install-manifest/1');
    Problems := 'install-manifest.json（schema 不符）';
    ManifestOk := False;
  end
  else if Pos('"algorithm": "sha256"', Manifest) = 0 then
  begin
    Log('安装哈希清单损坏：算法不是 sha256');
    Problems := 'install-manifest.json（算法不是 sha256）';
    ManifestOk := False;
  end;
  for I := 0 to GetArrayLength(RequiredFiles) - 1 do
  begin
    if not FileExists(ExpandConstant('{app}') + '\' + RequiredFiles[I]) then
    begin
      Log('安装不完整：缺少 ' + RequiredFiles[I]);
      if Problems <> '' then
        Problems := Problems + #13#10;
      Problems := Problems + RequiredFiles[I] + '（缺失）';
      Continue;
    end;
    if not ManifestOk then
      Continue;
    RelPath := RequiredFiles[I];
    RelSlash := '';
    for J := 1 to Length(RelPath) do
      if RelPath[J] = '\' then
        RelSlash := RelSlash + '/'
      else
        RelSlash := RelSlash + RelPath[J];
    Needle := '"path": "' + RelSlash + '"';
    P := Pos(Needle, Manifest);
    if P = 0 then
    begin
      Log('安装哈希清单损坏：未覆盖必备文件 ' + RelSlash);
      if Problems <> '' then
        Problems := Problems + #13#10;
      Problems := Problems + RequiredFiles[I] + '（清单未覆盖）';
      Continue;
    end;
    Rest := Copy(Manifest, P + Length(Needle), Length(Manifest));
    if Pos(Needle, Rest) > 0 then
    begin
      Log('安装哈希清单损坏：存在重复路径 ' + RelSlash);
      if Problems <> '' then
        Problems := Problems + #13#10;
      Problems := Problems + RequiredFiles[I] + '（清单重复路径）';
      Continue;
    end;
    Q := Pos('"sha256": "', Rest);
    Expected := '';
    if Q > 0 then
      Expected := Lowercase(Copy(Rest, Q + 11, 64));
    if (Length(Expected) <> 64) or
       (Copy(Rest, Q + 11 + 64, 1) <> '"') then
    begin
      Log('安装哈希清单损坏：' + RelSlash + ' 的 sha256 非法');
      if Problems <> '' then
        Problems := Problems + #13#10;
      Problems := Problems + RequiredFiles[I] + '（清单哈希非法）';
      Continue;
    end;
    for J := 1 to 64 do
      if Pos(Expected[J], '0123456789abcdef') = 0 then
        Expected := '';
    if Expected = '' then
    begin
      Log('安装哈希清单损坏：' + RelSlash + ' 的 sha256 非十六进制');
      if Problems <> '' then
        Problems := Problems + #13#10;
      Problems := Problems + RequiredFiles[I] + '（清单哈希非法）';
      Continue;
    end;
    Actual := Lowercase(GetSHA256OfFile(
      ExpandConstant('{app}') + '\' + RequiredFiles[I]));
    if Actual <> Expected then
    begin
      Log('安装后文件哈希不符：' + RequiredFiles[I] +
        '（清单 ' + Copy(Expected, 1, 12) + '，实测 ' +
        Copy(Actual, 1, 12) + '）');
      if Problems <> '' then
        Problems := Problems + #13#10;
      Problems := Problems + RequiredFiles[I] + '（哈希不符）';
    end;
  end;
  if Problems <> '' then
  begin
    InstallVerifyFailed := True;
    if not WizardSilent then
      MsgBox('安装不完整：以下必备文件缺失或哈希不符：' + #13#10 +
        Problems + #13#10 +
        '请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。',
        mbError, MB_OK);
  end;
end;

{ JSON 字符串转义（第三十二批 C）：install-info.json 路径含反斜杠/
  引号时不转义即坏 JSON。只转义 \ 与 " 与控制字符，UTF-8 原样。 }
function JsonEscape(const S: String): String;
var
  I: Integer;
  C: Char;
begin
  Result := '';
  for I := 1 to Length(S) do
  begin
    C := S[I];
    if C = '\' then
      Result := Result + '\\'
    else if C = '"' then
      Result := Result + '\"'
    else if Ord(C) < 32 then
      Result := Result + '\u' + Format('%.4x', [Ord(C)])
    else
      Result := Result + C;
  end;
end;

{ 回填单写跟踪（第一百零五批 C）：只记失败不中断其余回填，
  同 PS1 catch 前已写部分保留、警告继续口径。 }
procedure TrackBackfillRegWrite(const Ok: Boolean);
begin
  if not Ok then
    BackfillRegWriteFailed := True;
end;

{ 旧登记哨兵删除跟踪（第一百零六批 C）：只记失败不中断其余
  清理，同 PS1 catch 前已删部分保留、警告继续口径。 }
procedure TrackLegacyRegDelete(const Ok: Boolean);
begin
  if not Ok then
    LegacyRegDeleteFailed := True;
end;

{ 旧快捷方式删除跟踪（第一百零九批 C）：只删删前存在的链，
  删后仍在即记失败汇总警告，不中断其余清理，同 PS1 残留
  收集警告继续口径。 }
procedure TrackStaleLinkDelete(const Path: String);
begin
  if FileExists(Path) and (not DeleteFile(Path)) then
    StaleLinkDeleteFailed := True;
end;

{ 空组目录删除跟踪（第一百一十七批 C，同 zip PS1 用户空组
  目录 116C/公共空组目录 114C 删后复核收集残留口径，NSI 经
  收尾 PS1 同口径）：opt-out 与单位置去重四处此前裸
  RemoveDir、返回值全丢弃，已知链删净但空 Jarvis 组目录被
  锁/公共位置无权限时空组残留开始菜单而安装报成功。空才
  删，删后仍在且仍空记失败汇总警告继续不阻断；目录非空
  （用户自加件）不删不误报，删后被放入文件亦不误报。 }
procedure TrackStaleGroupDirDelete(const Path: String);
begin
  if DirExists(Path) and (not DataDirHasContent(Path)) then
  begin
    RemoveDir(Path);
    if DirExists(Path) and (not DataDirHasContent(Path)) then
      StaleLinkDeleteFailed := True;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Marker: TArrayOfString;
  Info: TArrayOfString;
  Notes: TArrayOfString;
  HklmDir: String;
  InstallDateStr: String;
  EstimatedSizeKb: Cardinal;
  HasEstimatedSize: Boolean;
  VersionMajorValue: Integer;
  VersionMinorValue: Integer;
  HasVersionMajorMinor: Boolean;
  PurgeCode: Integer;
  RegWriteFailed: Boolean;
  MarkerWriteFailed: String;
begin
  if CurStep = ssPostInstall then
  begin
    MarkerWriteFailed := '';
    { 未注入信任锚覆盖升级清陈旧值（第五十七批 C，同 zip PS1
      未盖章删值、NSI 经收尾 PS1 同口径）：Registry 两项无宏
      时被预处理剔除、只不写新值，上次带信任锚安装留下的旧
      公钥/旧清单地址会继续生效，自动升级仍指向旧渠道，与
      「没有注入时 source_configured=false」矛盾。两值归安装器
      所有（uninsdeletevalue），无宏即成对删除；
      ChangesEnvironment=yes 负责广播环境变更。半注入同理：
      只注入一项时另一项陈旧值与新值拼成错配信任锚。清除失败
      显性化（第一百零八批 C）：只跟踪删前存在的值，汇总警告
      见 ssPostInstall 末段。 }
    TrustAnchorDeleteFailed := False;
    StaleLinkDeleteFailed := False;
#ifndef UpgradePublicKey
    if RegValueExists(HKCU, 'Environment', 'JARVIS_UPGRADE_PUBLIC_KEY') and
       (not RegDeleteValue(HKCU, 'Environment', 'JARVIS_UPGRADE_PUBLIC_KEY')) then
      TrustAnchorDeleteFailed := True;
#endif
#ifndef UpgradeManifestUrl
    if RegValueExists(HKCU, 'Environment', 'JARVIS_UPGRADE_MANIFEST_URL') and
       (not RegDeleteValue(HKCU, 'Environment', 'JARVIS_UPGRADE_MANIFEST_URL')) then
      TrustAnchorDeleteFailed := True;
#endif
    { opt-out 同步删旧已知链（第五十八批 C，同 zip PS1
      -NoDesktopShortcut/-NoStartMenuShortcut 与 NSI
      /NODESKTOP//NOSTARTMENU 经收尾 PS1 的 55C/56C 口径）：
      取消 desktopicon（或 /TASKS=!desktopicon）此前只不建新
      桌面链，上次装的 (autodesktop)\Jarvis.lnk 原样留着，取消
      等于没取消；/NOICONS 同理只清 InstallDelete 的 (group)，
      PS1 面建的顶层 (userprograms)\Jarvis.lnk 残留。只删与各面
      卸载删除集一致的已知链名；(group) 仍归 InstallDelete 按
      解析组名清，不另删默认组，/GROUP= 验收隔离不受影响。
      桌面链删除用与 Icons 建链同一 (autodesktop) 常量，
      lowest/allusers 两种模式都删到建链的那个位置。桌面已知
      链两名同删（第五十九批 C）：PS1 名 Jarvis.lnk 与 ISS 自有
      AppName 名「Jarvis · 贾维斯.lnk」——58C 只删前者，取消
      desktopicon 后上次 ISS 自己建的桌面链原样留着。 }
    if not WizardIsTaskSelected('desktopicon') then
    begin
      TrackStaleLinkDelete(ExpandConstant('{autodesktop}\Jarvis.lnk'));
      TrackStaleLinkDelete(ExpandConstant('{autodesktop}\Jarvis · 贾维斯.lnk'));
      { 双位置同删（第七十批 C，同 UninstallDelete）：上次全机
        装的链在公共桌面、PS1/单用户装的在用户桌面，只删
        (autodesktop) 随本次模式解析的那一处，另一处 opt-out
        后原样留着。无权限删公共位置时 DeleteFile 只返回
        False，不阻断安装。 }
      TrackStaleLinkDelete(ExpandConstant('{userdesktop}\Jarvis.lnk'));
      TrackStaleLinkDelete(ExpandConstant('{userdesktop}\Jarvis · 贾维斯.lnk'));
      TrackStaleLinkDelete(ExpandConstant('{commondesktop}\Jarvis.lnk'));
      TrackStaleLinkDelete(ExpandConstant('{commondesktop}\Jarvis · 贾维斯.lnk'));
    end;
    { 桌面链单名去重（第九十三批 C）：本面建 AppName 名桌面链、
      zip/NSI 面建 Jarvis.lnk，两名此前只在 opt-out 时互删，
      正常换面覆盖（桌面链启用）后两条同目标图标并存。组链
      已有同类去重（InstallDelete 整组清、PS1 建组前清已知
      集），桌面同理：本面启用桌面链时删 PS1 名（用户+公共
      双位置，无权限只返回 False 不阻断），只留本面一条；
      PS1 面启用时对称删本面名（NSI 经收尾 PS1 同口径）。 }
    if WizardIsTaskSelected('desktopicon') then
    begin
      TrackStaleLinkDelete(ExpandConstant('{userdesktop}\Jarvis.lnk'));
      TrackStaleLinkDelete(ExpandConstant('{commondesktop}\Jarvis.lnk'));
    end;
    if WizardNoIcons then
    begin
      TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis.lnk'));
      { 公共开始菜单同集删（第七十批 C）：全机装的组链在
        (commonprograms)，本次单用户 /NOICONS 时 (group) 解析
        到用户组、InstallDelete 清不到公共组，已知链名逐个删、
        组目录空才删（RemoveDir 非空自动失败），不递归。 }
      TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis.lnk'));
      TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis\Jarvis.lnk'));
      TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis\使用说明.lnk'));
      TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis\许可证与合规材料（离线）.lnk'));
      TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis\收集诊断信息（离线）.lnk'));
      TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis\测试证书工具（安装信任）.lnk'));
      TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis\测试证书工具（移除信任）.lnk'));
      TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis\卸载 Jarvis.lnk'));
      TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis\Jarvis · 贾维斯.lnk'));
      TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis\卸载 Jarvis · 贾维斯.lnk'));
      TrackStaleGroupDirDelete(ExpandConstant('{commonprograms}\Jarvis'));
      { 用户组同集删（第九十四批 C）：全机 /NOICONS 时
        InstallDelete 段的 (group) 解析到公共组，用户组已知集
        此前无人删，取消开始菜单后用户组原样留着；单用户
        时 (group) 已整组清过，此处逐个删为空操作。组名守卫
        保 /GROUP= 验收隔离，不碰真实 Jarvis 组。 }
      if WizardGroupValue = 'Jarvis' then
      begin
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis\Jarvis.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis\使用说明.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis\许可证与合规材料（离线）.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis\收集诊断信息（离线）.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis\测试证书工具（安装信任）.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis\测试证书工具（移除信任）.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis\卸载 Jarvis.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis\Jarvis · 贾维斯.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis\卸载 Jarvis · 贾维斯.lnk'));
        TrackStaleGroupDirDelete(ExpandConstant('{userprograms}\Jarvis'));
      end;
    end;
    { 开始菜单单位置去重（第九十四批 C）：本面顶层链与组链
      随模式落公共/用户 Programs，zip/NSI 面恒落用户位置，
      两套此前只在 opt-out 时互删（70C），正常换面覆盖后
      顶层双链、组内两名变体并存，旧半套指同一程序树但
      元数据陈旧。桌面已有同类去重（93C），开始菜单同理：
      启用时删本次未建的另一位置已知集（组目录空才删、
      不递归，用户自加件保留；单用户删公共位置无权限时
      DeleteFile 只返回 False 不阻断）。组名守卫同顶层链
      创建守卫，/GROUP= 验收安装不碰真实 Jarvis 组。 }
    if (not WizardNoIcons) and (WizardGroupValue = 'Jarvis') then
    begin
      if IsAdminInstallMode then
      begin
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis\Jarvis.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis\使用说明.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis\许可证与合规材料（离线）.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis\收集诊断信息（离线）.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis\测试证书工具（安装信任）.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis\测试证书工具（移除信任）.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis\卸载 Jarvis.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis\Jarvis · 贾维斯.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{userprograms}\Jarvis\卸载 Jarvis · 贾维斯.lnk'));
        TrackStaleGroupDirDelete(ExpandConstant('{userprograms}\Jarvis'));
      end
      else
      begin
        TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis\Jarvis.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis\使用说明.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis\许可证与合规材料（离线）.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis\收集诊断信息（离线）.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis\测试证书工具（安装信任）.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis\测试证书工具（移除信任）.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis\卸载 Jarvis.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis\Jarvis · 贾维斯.lnk'));
        TrackStaleLinkDelete(ExpandConstant('{commonprograms}\Jarvis\卸载 Jarvis · 贾维斯.lnk'));
        TrackStaleGroupDirDelete(ExpandConstant('{commonprograms}\Jarvis'));
      end;
    end;
    { marker 必须 UTF-8（带 BOM）：安装路径可能含中文/非 ASCII 字符，用系统
      ANSI 代码页写会在非中文系统上变成乱码，启动器就找不到数据目录。
      SaveStringsToUTF8File 实测写出 EF BB BF + UTF-8 + CRLF；启动器按
      utf-8-sig 读，Notepad / PowerShell 默认也能正确识别 BOM。
      Jarvis.bat 本身**不解析**这个文件（cmd 无法可靠解码 UTF-8 路径），
      统一交给 runtime\python.exe 读，见 packaging\stage_payload.py。 }
    SetArrayLength(Marker, 1);
    Marker[0] := ResolvedDataDir;
    { marker/回执/说明三写失败显性化（第一百一十一批 C，同 zip
      PS1 WriteAllText/Out-File 在 ErrorActionPreference=Stop 下
      抛错、NSI 经收尾 PS1 非零 Abort 口径）：此前三处
      SaveStringsToUTF8File 返回值全丢弃，文件被锁/杀毒占用/
      ACL 拒绝时旧 data-dir.txt 仍指旧数据目录（或无 marker
      回退默认目录）而安装报成功，启动后打开另一份数据、
      账号与 Key 看似丢失。失败文件名收集，ssPostInstall
      末段汇总警告不阻断（程序文件已装完，同登记写失败
      口径），静默安装只记日志。 }
    if not SaveStringsToUTF8File(ExpandConstant('{app}') + '\data-dir.txt', Marker, False) then
      MarkerWriteFailed := MarkerWriteFailed + 'data-dir.txt' + #13#10;
    { 安装回执与 PS1 面同形（第三十二批 C）：此前 ISS 面不写
      install-info.json，ISS 覆盖 PS1 安装时旧回执（旧版本/旧目录）
      原样留存、ISS 首装则无回执。rebuild/packaging/built_at 三项
      是打包盖章参数，ISS 面无盖章通道，如实记 unstamped 不伪造。 }
    SetArrayLength(Info, 1);
    Info[0] := '{"version": "' + JsonEscape('{#AppVersion}') +
      '", "rebuild_head": "unstamped", "packaging_head": "unstamped"' +
      ', "built_at": "unstamped", "install_dir": "' +
      JsonEscape(ExpandConstant('{app}')) + '", "data_dir": "' +
      JsonEscape(ResolvedDataDir) + '", "backup_root": "' +
      JsonEscape(GetBackupRoot('')) + '"}';
    if not SaveStringsToUTF8File(ExpandConstant('{app}') + '\install-info.json', Info, False) then
      MarkerWriteFailed := MarkerWriteFailed + 'install-info.json' + #13#10;
    CheckRequiredFiles;
    { 覆盖残留清理失败显性化（第一百零三批 C，同 zip PS1 警告
      继续与 NSI 经收尾 PS1 同口径）：按新包 prune-manifest.json
      删剪枝旧件 + config 下新版已不随包的旧配置（production.yaml
      /docker.env 等，清单由新包提供、已覆盖到 (app)，新版恢复
      的文件不会被误删；关闭剪枝时 enabled=false 空转）。此前
      本面在 Run 裸跑、Inno 忽略退出码，残留被锁/半删时旧
      配置与新版混跑仍报安装成功，PS1 面却显性警告。改在此
      核对通过后 Exec（同 PS1 核对后顺序；核对失败的损坏树
      不跑，同 PS1 先 throw），校验 Exec 结果与退出码，缺脚本/
      缺运行时同警告；失败不阻断安装、不置核对失败，静默安装
      只写日志不弹框，可重跑脚本补清。 }
    if not InstallVerifyFailed then
    begin
      PurgeCode := 0;
      if FileExists(ExpandConstant('{app}\scripts\purge_upgrade_residue.py')) and
         FileExists(ExpandConstant('{app}\runtime\python.exe')) then
      begin
        if (not Exec(ExpandConstant('{app}\runtime\python.exe'),
                '"' + ExpandConstant('{app}\scripts\purge_upgrade_residue.py') +
                '" --root "' + ExpandConstant('{app}') + '"',
                ExpandConstant('{app}'), SW_HIDE,
                ewWaitUntilTerminated, PurgeCode)) or
           (PurgeCode <> 0) then
        begin
          Log('覆盖残留清理未完全成功：purge_upgrade_residue.py 返回 ' +
            IntToStr(PurgeCode));
          if not WizardSilent then
            MsgBox('警告：覆盖残留清理未完全成功（purge_upgrade_residue.py 返回 ' +
              IntToStr(PurgeCode) +
              '），安装继续；旧版残留文件可能仍在程序目录，可重跑该脚本补清。',
              mbInformation, MB_OK);
        end;
      end
      else
      begin
        Log('覆盖残留清理未完全成功：缺 scripts\purge_upgrade_residue.py 或 runtime\python.exe');
        if not WizardSilent then
          MsgBox('警告：覆盖残留清理未完全成功（缺 scripts\purge_upgrade_residue.py 或 runtime\python.exe），安装继续。',
            mbInformation, MB_OK);
      end;
    end;
    { 安装器自己回读 marker 时走 ReadDataDirMarker（UTF8Decode + 往返校验），
      能解 UTF-8（带/不带 BOM）与旧版 ANSI；同一份路径另存到卸载键 DataDir
      （REG_SZ，Unicode 原生），供覆盖升级与卸载读取。两处都由同一次解析结果
      写入，不会分叉。
      只在 Inno 实际使用的卸载键下写（HKCU，或已存在的 HKLM 键），
      避免多造一个卸载器清理不掉的孤立键。 }
    { 全机模式（/ALLUSERS）Inno 卸载登记在 HKLM，HKCU 无条件写
      DataDir 会造一个只有 DataDir 的孤儿键（第六十九批 C）：
      RegisteredDataDir 逐 hive 要求 InstallLocation 同目录才认、
      卸载 CleanIs1UninstallKey 凭 InstallLocation/UninstallString
      判定，两者皆无的 HKCU 残键读不到也删不掉。HKCU 只在单用户
      模式写（Inno 本体登记同 hive）；全机模式的 DataDir 由下方
      HKLM 同目录分支记录。 }
    { 核心登记写失败显性化（第一百零四批 C，同 zip PS1 警告
      继续口径）：LIUHAO 登记三值与卸载键 DataDir 是其它安装面
      第二份检测、降级守卫 fallback 与跨用户卸载痕迹清理所读，
      此前本面全部 RegWrite 返回值丢弃，注册表 ACL/策略拒绝时
      副本对其它面不可见或 Version/DataDir 陈旧而安装报成功。
      核心七写逐个查返回值汇总，警告一次不阻断（下方汇总处）。 }
    RegWriteFailed := False;
    BackfillRegWriteFailed := False;
    LegacyRegDeleteFailed := False;
    if not IsAdminInstallMode then
      if not RegWriteStringValue(HKCU, UninstallKeyPath, 'DataDir',
           ResolvedDataDir) then
        RegWriteFailed := True;
    { HKLM 卸载键 DataDir 只补指向本目录的登记（第三十七批 C，同
      PS1 36C 同目录守卫）：此前 HKLM InstallLocation 只要存在就写，
      装第二份会劫持第一份的登记数据目录。 }
    if RegQueryStringValue(HKLM, UninstallKeyPath, 'InstallLocation', HklmDir)
       and SameDir(HklmDir, ExpandConstant('{app}')) then
      if not RegWriteStringValue(HKLM, UninstallKeyPath, 'DataDir',
           ResolvedDataDir) then
        RegWriteFailed := True;
    { 跨面登记（第二十五批 C）：与 zip 面同写 HKCU InstallDir，
      NSIS/zip 面据此检测第二份；沙箱异 GUID 不写，不污染真实登记。 }
    if IsProductAppId then
    begin
      if not RegWriteStringValue(HKCU, 'Software\LIUHAO GLOBAL\Jarvis',
           'InstallDir', ExpandConstant('{app}')) then
        RegWriteFailed := True;
      if not RegWriteStringValue(HKCU, 'Software\LIUHAO GLOBAL\Jarvis',
           'Version', '{#AppVersion}') then
        RegWriteFailed := True;
      if not RegWriteStringValue(HKCU, 'Software\LIUHAO GLOBAL\Jarvis',
           'DataDir', ResolvedDataDir) then
        RegWriteFailed := True;
      { NSI 面 HKLM 登记指向本目录时同步补 HKLM DataDir（第三十七批
        C，同 PS1 36C）：否则跨用户 NSI 卸载读到陈旧数据目录。
        HKLM Version 同目录同步刷新（第六十三批 C，同 PS1）：NSI 装
        后 ISS 覆盖此前只刷新 HKCU Version，HKLM 陈旧值会在
        version.py 缺失时被降级守卫 fallback 读到、放行降级。 }
      HklmDir := '';
      if RegQueryStringValue(HKLM, 'Software\LIUHAO GLOBAL\Jarvis',
           'InstallDir', HklmDir)
         and SameDir(HklmDir, ExpandConstant('{app}')) then
      begin
        if not RegWriteStringValue(HKLM, 'Software\LIUHAO GLOBAL\Jarvis',
             'DataDir', ResolvedDataDir) then
          RegWriteFailed := True;
        if not RegWriteStringValue(HKLM, 'Software\LIUHAO GLOBAL\Jarvis',
             'Version', '{#AppVersion}') then
          RegWriteFailed := True;
      end;
      { 大小/日期回填值（第七十五批 C，同 NSI 面新登记与 PS1
        同段）：Inno 自动给本面 _is1 登记写 EstimatedSize/
        InstallDate，旧 NSI 登记两值皆无、未被 Inno 本次写入的
        蜂巢 _is1 两值陈旧，应用和功能/winget 清单大小与安装
        日期空白或过期。日期取本次安装日 yyyyMMdd；大小抄 Inno
        给本面登记写的 EstimatedSize（同程序树，不另走树实测），
        读不到就不写大小、绝不写 0 冒充。 }
      InstallDateStr := GetDateTimeString('yyyy-mm-dd', '-', ':');
      StringChangeEx(InstallDateStr, '-', '', True);
      if IsAdminInstallMode then
        HasEstimatedSize := RegQueryDWordValue(HKLM, UninstallKeyPath,
          'EstimatedSize', EstimatedSizeKb)
      else
        HasEstimatedSize := RegQueryDWordValue(HKCU, UninstallKeyPath,
          'EstimatedSize', EstimatedSizeKb);
      { 数字版号回填值（第八十六批 C，同 NSI 面新登记与 PS1
        同段）：主/次号从 (#AppVersion) 派生，解析不了下方
        同步跳过、绝不写假数字。 }
      HasVersionMajorMinor := AppVersionMajorMinor(
        VersionMajorValue, VersionMinorValue);
      { 跨面卸载项版本同步（第六十三批 C，同 PS1）：NSI 的 HKLM
        Uninstall\Jarvis 与两蜂巢 _is1 在换面覆盖同目录后此前无人
        刷新 DisplayVersion（NSI 项连 DisplayName），应用和功能显
        旧版，降级守卫 fallback 先读 HKLM Uninstall\Jarvis 陈旧值。
        只刷新已存在且 InstallLocation 指向本目录的登记，绝不新建
        别面卸载入口、绝不劫持另一份副本。 }
      HklmDir := '';
      if RegQueryStringValue(HKLM,
           'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
           'InstallLocation', HklmDir)
         and SameDir(HklmDir, ExpandConstant('{app}')) then
      begin
        TrackBackfillRegWrite(RegWriteStringValue(HKLM,
          'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
          'DisplayVersion', '{#AppVersion}'));
        TrackBackfillRegWrite(RegWriteStringValue(HKLM,
          'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
          'DisplayName', 'Jarvis · 贾维斯 {#AppVersion}'));
        { 发布者回填（第七十四批 C，同 AppPublisher 与 NSI 登记）：
          三面发布者统一 LIUHAO GLOBAL（同签名证书 CN），旧登记
          陈旧 Publisher 换面覆盖时一并刷正；同目录守卫同上。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKLM,
          'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
          'Publisher', 'LIUHAO GLOBAL'));
        { 大小/日期回填（第七十五批 C）：旧 NSI 登记两值皆无，
          同目录一并补齐；同目录守卫同上。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKLM,
          'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
          'InstallDate', InstallDateStr));
        if HasEstimatedSize then
          TrackBackfillRegWrite(RegWriteDWordValue(HKLM,
            'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
            'EstimatedSize', EstimatedSizeKb));
        { 无修改/修复入口回填（第七十六批 C，同 NSI 面新登记与
          PS1 同段）：三面都没有 ModifyPath 修改程序，旧 NSI 登记
          不写 NoModify/NoRepair，应用和功能留一个无处可去的
          「修改」按钮（回退到 UninstallString 可能拉起卸载器）；
          同目录守卫同上。 }
        TrackBackfillRegWrite(RegWriteDWordValue(HKLM,
          'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
          'NoModify', 1));
        TrackBackfillRegWrite(RegWriteDWordValue(HKLM,
          'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
          'NoRepair', 1));
        { 静默卸载登记回填（第七十三批 C，同 NSI 面新登记与 PS1
          同段）：旧 NSI 登记只有 UninstallString，本面 _is1 入口
          的 QuietUninstallString 由 Inno 自动写、NSI 入口却没有，
          winget/Intune 对该入口找不到静默命令。卸载器本体还在
          才写，绝不指向缺失 exe；同目录守卫同上。 }
        if FileExists(ExpandConstant('{app}\Uninstall-Jarvis.exe')) then
          TrackBackfillRegWrite(RegWriteStringValue(HKLM,
            'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
            'QuietUninstallString',
            '"' + ExpandConstant('{app}') +
            '\Uninstall-Jarvis.exe" /S'));
        { 使用说明登记回填（第七十八批 C，同 NSI 面新登记与 PS1
          同段）：三面卸载登记此前都不写 Readme，应用和功能详情
          里使用说明无入口。START-HERE.txt 是三面必需文件，在位
          才写、绝不指向缺失文件；同目录守卫同上。 }
        if FileExists(ExpandConstant('{app}\START-HERE.txt')) then
          TrackBackfillRegWrite(RegWriteStringValue(HKLM,
            'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
            'Readme', ExpandConstant('{app}\START-HERE.txt')));
        { 发布者/更新链接回填（第七十九批 C，同 NSI 面新登记与
          PS1 同段）：三面卸载登记此前都不写 URLInfoAbout/
          URLUpdateInfo，应用和功能详情里发布者网站与更新信息
          无链接；公网发布页是 README 声明的获取与安装唯一入口。
          同目录守卫同上。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKLM,
          'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
          'URLInfoAbout', 'https://yhd952700-prog.github.io/liuhao-release/'));
        TrackBackfillRegWrite(RegWriteStringValue(HKLM,
          'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
          'URLUpdateInfo', 'https://yhd952700-prog.github.io/liuhao-release/'));
        { 支持链接回填（第八十批 C，同 NSI 面新登记与 PS1 同段）：
          三面卸载登记此前都不写 HelpLink，应用和功能详情里
          支持/帮助无链接；指向公网发布页。同目录守卫同上。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKLM,
          'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
          'HelpLink', 'https://yhd952700-prog.github.io/liuhao-release/'));
        { 产品说明回填（第八十二批 C）：三面卸载登记此前都不写
          Comments，应用和功能详情里无产品说明；三面同一产品
          一句话。同目录守卫同上。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKLM,
          'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
          'Comments', 'Jarvis · 贾维斯 AI 员工平台'));
        { 联系方式回填（第八十三批 C）：三面卸载登记此前都不写
          Contact，应用和功能详情里无联系方式；三面同一联系
          方式（公司邮箱 + WhatsApp）。同目录守卫同上。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKLM,
          'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
          'Contact', 'info@liuhaoglobal.com · WhatsApp +852 9871 8421'));
        { 支持电话回填（第八十四批 C）：三面卸载登记此前都不写
          HelpTelephone，应用和功能支持信息里支持电话一栏空白；
          三面同一支持电话（明示 WhatsApp）。同目录守卫同上。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKLM,
          'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
          'HelpTelephone', 'WhatsApp +852 9871 8421'));
        { 卸载图标回填（第八十五批 C）：DisplayIcon 是 NSI 自写、
          本面以 UninstallDisplayIcon 自写、63C 同步却从不回填
          的唯一字段，换面覆盖后旧 NSI 登记图标缺失/陈旧、应用
          和功能显默认空白图标。随包图标在位才写、绝不指向缺失
          文件；同目录守卫同上，绝不新建别面入口。 }
        if FileExists(ExpandConstant('{app}\assets\jarvis.ico')) then
          TrackBackfillRegWrite(RegWriteStringValue(HKLM,
            'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
            'DisplayIcon', ExpandConstant('{app}\assets\jarvis.ico')));
        { 数字版号回填（第八十六批 C）：旧 NSI 登记无
          VersionMajor/VersionMinor 或换面覆盖后陈旧，与
          DisplayVersion 同步刷正；同目录守卫同上，绝不
          新建别面入口。 }
        if HasVersionMajorMinor then
        begin
          TrackBackfillRegWrite(RegWriteDWordValue(HKLM,
            'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
            'VersionMajor', VersionMajorValue));
          TrackBackfillRegWrite(RegWriteDWordValue(HKLM,
            'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
            'VersionMinor', VersionMinorValue));
        end;
        { 产品语言回填（第八十七批 C，同 NSI 面新登记与 PS1
          同段）：产品界面中文（本面默认 chinesesimplified、
          english 仅安装器文案回退），但三面此前都不显式写
          Language DWORD，旧 NSI 登记缺失、清单语言检测读不
          到；写 zh-CN 2052，绝不把英文文案回退登记为产品
          语言。同目录守卫同上，绝不新建别面入口。 }
        TrackBackfillRegWrite(RegWriteDWordValue(HKLM,
          'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
          'Language', 2052));
        { 安装来源回填（第八十八批 C，同 NSI 面新登记与 PS1
          同段）：三面卸载登记此前都不写 InstallSource，清
          单/支持工具读不到这份副本从哪装的；写本安装器源
          目录 src。同目录守卫同上，绝不新建别面入口。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKLM,
          'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
          'InstallSource', ExpandConstant('{src}')));
      end;
      HklmDir := '';
      if RegQueryStringValue(HKCU, UninstallKeyPath,
           'InstallLocation', HklmDir)
         and SameDir(HklmDir, ExpandConstant('{app}')) then
      begin
        TrackBackfillRegWrite(RegWriteStringValue(HKCU, UninstallKeyPath, 'DisplayVersion', '{#AppVersion}'));
        { 显示名回填（第八十一批 C）：旧 _is1 登记显示名无版本号，
          与 NSI 面「Jarvis 版本号」又不一致；统一 AppVerName 式，
          未被 Inno 本次写入的蜂巢亦经此同目录同步补齐。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKCU, UninstallKeyPath, 'DisplayName', 'Jarvis · 贾维斯 {#AppVersion}'));
        { 发布者回填（第七十四批 C）：未被 Inno 本次写入的蜂巢
          可能仍留旧 "Jarvis" Publisher，同目录一并刷正。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKCU, UninstallKeyPath, 'Publisher', 'LIUHAO GLOBAL'));
        { 大小/日期刷新（第七十五批 C）：未被 Inno 本次写入的
          蜂巢两值陈旧，同目录一并刷正。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKCU, UninstallKeyPath, 'InstallDate', InstallDateStr));
        if HasEstimatedSize then
          TrackBackfillRegWrite(RegWriteDWordValue(HKCU, UninstallKeyPath, 'EstimatedSize', EstimatedSizeKb));
        { 无修改/修复入口回填（第七十六批 C）：未被 Inno 本次
          写入的蜂巢 _is1 同理不留死「修改」按钮。 }
        TrackBackfillRegWrite(RegWriteDWordValue(HKCU, UninstallKeyPath, 'NoModify', 1));
        TrackBackfillRegWrite(RegWriteDWordValue(HKCU, UninstallKeyPath, 'NoRepair', 1));
        { 使用说明登记回填（第七十八批 C）：_is1 登记同理补
          Readme 指向随包 START-HERE.txt，在位才写；本面自有
          蜂巢登记亦经此同目录同步补齐，Inno 本身不写 Readme。 }
        if FileExists(ExpandConstant('{app}\START-HERE.txt')) then
          TrackBackfillRegWrite(RegWriteStringValue(HKCU, UninstallKeyPath, 'Readme',
            ExpandConstant('{app}\START-HERE.txt')));
        { 发布者/更新链接回填（第七十九批 C）：_is1 登记同理补
          URLInfoAbout/URLUpdateInfo 指向公网发布页；未被 Inno
          本次写入的蜂巢亦经此同目录同步补齐。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKCU, UninstallKeyPath, 'URLInfoAbout',
          'https://yhd952700-prog.github.io/liuhao-release/'));
        TrackBackfillRegWrite(RegWriteStringValue(HKCU, UninstallKeyPath, 'URLUpdateInfo',
          'https://yhd952700-prog.github.io/liuhao-release/'));
        { 支持链接回填（第八十批 C）：_is1 登记同理补 HelpLink
          指向公网发布页；未被 Inno 本次写入的蜂巢亦经此同目录
          同步补齐。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKCU, UninstallKeyPath, 'HelpLink',
          'https://yhd952700-prog.github.io/liuhao-release/'));
        { 产品说明回填（第八十二批 C）：_is1 登记同理补 Comments
          产品一句话；未被 Inno 本次写入的蜂巢亦经此同目录
          同步补齐。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKCU, UninstallKeyPath, 'Comments', 'Jarvis · 贾维斯 AI 员工平台'));
        { 联系方式回填（第八十三批 C）：_is1 登记同理补 Contact
          联系方式；未被 Inno 本次写入的蜂巢亦经此同目录
          同步补齐。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKCU, UninstallKeyPath, 'Contact', 'info@liuhaoglobal.com · WhatsApp +852 9871 8421'));
        { 支持电话回填（第八十四批 C）：_is1 登记同理补
          HelpTelephone 支持电话；未被 Inno 本次写入的蜂巢亦经
          此同目录同步补齐。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKCU, UninstallKeyPath, 'HelpTelephone', 'WhatsApp +852 9871 8421'));
        { 卸载图标回填（第八十五批 C）：_is1 登记同理补
          DisplayIcon 指向随包图标，在位才写；未被 Inno 本次
          写入的蜂巢亦经此同目录同步补齐。 }
        if FileExists(ExpandConstant('{app}\assets\jarvis.ico')) then
          TrackBackfillRegWrite(RegWriteStringValue(HKCU, UninstallKeyPath, 'DisplayIcon',
            ExpandConstant('{app}\assets\jarvis.ico')));
        { 数字版号回填（第八十六批 C）：_is1 登记同理补
          VersionMajor/VersionMinor，与 DisplayVersion 同步；
          未被 Inno 本次写入的蜂巢亦经此同目录同步补齐。 }
        if HasVersionMajorMinor then
        begin
          TrackBackfillRegWrite(RegWriteDWordValue(HKCU, UninstallKeyPath, 'VersionMajor',
            VersionMajorValue));
          TrackBackfillRegWrite(RegWriteDWordValue(HKCU, UninstallKeyPath, 'VersionMinor',
            VersionMinorValue));
        end;
        { 产品语言回填（第八十七批 C）：_is1 登记同理补
          Language zh-CN 2052；本面自有蜂巢亦经此同目录同步
          补齐，不依赖 Inno 本身是否写该值，未被 Inno 本次
          写入的蜂巢亦同。 }
        TrackBackfillRegWrite(RegWriteDWordValue(HKCU, UninstallKeyPath, 'Language', 2052));
        { 安装来源回填（第八十八批 C）：_is1 登记同理补
          InstallSource 为本安装器源目录 (src)；本面自有蜂
          巢亦经此同目录同步补齐，不依赖 Inno 本身是否写该
          值，未被 Inno 本次写入的蜂巢亦同。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKCU, UninstallKeyPath,
          'InstallSource', ExpandConstant('{src}')));
      end;
      HklmDir := '';
      if RegQueryStringValue(HKLM, UninstallKeyPath,
           'InstallLocation', HklmDir)
         and SameDir(HklmDir, ExpandConstant('{app}')) then
      begin
        TrackBackfillRegWrite(RegWriteStringValue(HKLM, UninstallKeyPath, 'DisplayVersion', '{#AppVersion}'));
        { 显示名回填（第八十一批 C）：_is1 登记同理统一为
          AppVerName 式「Jarvis · 贾维斯 版本号」。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKLM, UninstallKeyPath, 'DisplayName', 'Jarvis · 贾维斯 {#AppVersion}'));
        TrackBackfillRegWrite(RegWriteStringValue(HKLM, UninstallKeyPath, 'Publisher', 'LIUHAO GLOBAL'));
        TrackBackfillRegWrite(RegWriteStringValue(HKLM, UninstallKeyPath, 'InstallDate', InstallDateStr));
        if HasEstimatedSize then
          TrackBackfillRegWrite(RegWriteDWordValue(HKLM, UninstallKeyPath, 'EstimatedSize', EstimatedSizeKb));
        { 无修改/修复入口回填（第七十六批 C）：未被 Inno 本次
          写入的蜂巢 _is1 同理不留死「修改」按钮。 }
        TrackBackfillRegWrite(RegWriteDWordValue(HKLM, UninstallKeyPath, 'NoModify', 1));
        TrackBackfillRegWrite(RegWriteDWordValue(HKLM, UninstallKeyPath, 'NoRepair', 1));
        { 使用说明登记回填（第七十八批 C）：_is1 登记同理补
          Readme 指向随包 START-HERE.txt，在位才写；本面自有
          蜂巢登记亦经此同目录同步补齐，Inno 本身不写 Readme。 }
        if FileExists(ExpandConstant('{app}\START-HERE.txt')) then
          TrackBackfillRegWrite(RegWriteStringValue(HKLM, UninstallKeyPath, 'Readme',
            ExpandConstant('{app}\START-HERE.txt')));
        { 发布者/更新链接回填（第七十九批 C）：_is1 登记同理补
          URLInfoAbout/URLUpdateInfo 指向公网发布页；未被 Inno
          本次写入的蜂巢亦经此同目录同步补齐。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKLM, UninstallKeyPath, 'URLInfoAbout',
          'https://yhd952700-prog.github.io/liuhao-release/'));
        TrackBackfillRegWrite(RegWriteStringValue(HKLM, UninstallKeyPath, 'URLUpdateInfo',
          'https://yhd952700-prog.github.io/liuhao-release/'));
        { 支持链接回填（第八十批 C）：_is1 登记同理补 HelpLink
          指向公网发布页；未被 Inno 本次写入的蜂巢亦经此同目录
          同步补齐。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKLM, UninstallKeyPath, 'HelpLink',
          'https://yhd952700-prog.github.io/liuhao-release/'));
        { 产品说明回填（第八十二批 C）：_is1 登记同理补 Comments
          产品一句话；未被 Inno 本次写入的蜂巢亦经此同目录
          同步补齐。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKLM, UninstallKeyPath, 'Comments', 'Jarvis · 贾维斯 AI 员工平台'));
        { 联系方式回填（第八十三批 C）：_is1 登记同理补 Contact
          联系方式；未被 Inno 本次写入的蜂巢亦经此同目录
          同步补齐。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKLM, UninstallKeyPath, 'Contact', 'info@liuhaoglobal.com · WhatsApp +852 9871 8421'));
        { 支持电话回填（第八十四批 C）：_is1 登记同理补
          HelpTelephone 支持电话；未被 Inno 本次写入的蜂巢亦经
          此同目录同步补齐。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKLM, UninstallKeyPath, 'HelpTelephone', 'WhatsApp +852 9871 8421'));
        { 卸载图标回填（第八十五批 C）：_is1 登记同理补
          DisplayIcon 指向随包图标，在位才写；未被 Inno 本次
          写入的蜂巢亦经此同目录同步补齐。 }
        if FileExists(ExpandConstant('{app}\assets\jarvis.ico')) then
          TrackBackfillRegWrite(RegWriteStringValue(HKLM, UninstallKeyPath, 'DisplayIcon',
            ExpandConstant('{app}\assets\jarvis.ico')));
        { 数字版号回填（第八十六批 C）：_is1 登记同理补
          VersionMajor/VersionMinor，与 DisplayVersion 同步；
          未被 Inno 本次写入的蜂巢亦经此同目录同步补齐。 }
        if HasVersionMajorMinor then
        begin
          TrackBackfillRegWrite(RegWriteDWordValue(HKLM, UninstallKeyPath, 'VersionMajor',
            VersionMajorValue));
          TrackBackfillRegWrite(RegWriteDWordValue(HKLM, UninstallKeyPath, 'VersionMinor',
            VersionMinorValue));
        end;
        { 产品语言回填（第八十七批 C）：_is1 登记同理补
          Language zh-CN 2052；本面自有蜂巢亦经此同目录同步
          补齐，不依赖 Inno 本身是否写该值，未被 Inno 本次
          写入的蜂巢亦同。 }
        TrackBackfillRegWrite(RegWriteDWordValue(HKLM, UninstallKeyPath, 'Language', 2052));
        { 安装来源回填（第八十八批 C）：_is1 登记同理补
          InstallSource 为本安装器源目录 (src)；本面自有蜂
          巢亦经此同目录同步补齐，不依赖 Inno 本身是否写该
          值，未被 Inno 本次写入的蜂巢亦同。 }
        TrackBackfillRegWrite(RegWriteStringValue(HKLM, UninstallKeyPath,
          'InstallSource', ExpandConstant('{src}')));
      end;
      { 旧 32 位视图登记清理（第七十七批 C）：旧 NSI 装的卸载项
        与 HKLM LIUHAO 登记在 WOW6432Node，覆盖同目录后不清，
        应用和功能留两个入口、旧项版本陈旧。只删指向本目录的，
        指向别处绝不动。删除失败显性化（第一百零六批 C）：两
        哨兵删除逐个跟踪汇总警告，Version/DataDir 可能不存在
        不跟踪免误报（同键 ACL 拒绝时哨兵必先失败）。 }
      HklmDir := '';
      if RegQueryStringValue(HKLM32,
           'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
           'InstallLocation', HklmDir)
         and SameDir(HklmDir, ExpandConstant('{app}')) then
        TrackLegacyRegDelete(RegDeleteKeyIncludingSubkeys(HKLM32,
          'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis'));
      HklmDir := '';
      if RegQueryStringValue(HKLM32, 'Software\LIUHAO GLOBAL\Jarvis',
           'InstallDir', HklmDir)
         and SameDir(HklmDir, ExpandConstant('{app}')) then
      begin
        TrackLegacyRegDelete(RegDeleteValue(HKLM32,
          'Software\LIUHAO GLOBAL\Jarvis', 'InstallDir'));
        RegDeleteValue(HKLM32, 'Software\LIUHAO GLOBAL\Jarvis',
          'Version');
        RegDeleteValue(HKLM32, 'Software\LIUHAO GLOBAL\Jarvis',
          'DataDir');
      end;
    end;
    { 核心登记写失败汇总警告（第一百零四批 C）：同 PS1 警告
      继续不阻断，静默安装只记日志不弹框。 }
    if RegWriteFailed then
    begin
      Log('警告：写入安装登记失败，安装继续；其它安装包可能检测不到' +
        '这份副本，跨用户卸载可能清不到数据痕迹。');
      if not WizardSilent then
        MsgBox('警告：写入安装登记失败，安装继续；其它安装包可能' +
          '检测不到这份副本，跨用户卸载可能清不到数据痕迹。',
          mbError, MB_OK);
    end;
    { 跨面回填写失败汇总警告（第一百零五批 C）：同 PS1 警告继续
      不阻断，静默安装只记日志不弹框。 }
    if BackfillRegWriteFailed then
    begin
      Log('警告：同步跨面卸载项版本登记失败，安装继续；应用和功能' +
        '可能仍显示旧版本。');
      if not WizardSilent then
        MsgBox('警告：同步跨面卸载项版本登记失败，安装继续；应用和' +
          '功能可能仍显示旧版本。', mbError, MB_OK);
    end;
    { 旧登记清理删除失败汇总警告（第一百零六批 C）：同 PS1 警告
      继续不阻断，静默安装只记日志不弹框。 }
    if LegacyRegDeleteFailed then
    begin
      Log('警告：清理旧版卸载入口登记失败，安装继续；应用和功能' +
        '可能仍显示重复的旧入口。');
      if not WizardSilent then
        MsgBox('警告：清理旧版卸载入口登记失败，安装继续；应用和' +
          '功能可能仍显示重复的旧入口。', mbError, MB_OK);
    end;
    { 旧信任锚清除失败汇总警告（第一百零八批 C）：同 PS1 警告
      继续不阻断，静默安装只记日志不弹框。 }
    if TrustAnchorDeleteFailed then
    begin
      Log('警告：清除旧升级信任锚失败，安装继续；旧公钥/清单地址' +
        '可能仍生效，自动升级可能仍指向旧渠道。');
      if not WizardSilent then
        MsgBox('警告：清除旧升级信任锚失败，安装继续；旧公钥/清单' +
          '地址可能仍生效，自动升级可能仍指向旧渠道，请手动删除 ' +
          'HKCU\Environment 下的 JARVIS_UPGRADE_PUBLIC_KEY / ' +
          'JARVIS_UPGRADE_MANIFEST_URL。', mbError, MB_OK);
    end;
    { 旧快捷方式删除失败汇总警告（第一百零九批 C）：同 PS1 警告
      继续不阻断，静默安装只记日志不弹框。 }
    if StaleLinkDeleteFailed then
    begin
      Log('警告：旧快捷方式未能删除，安装继续；已取消或去重的' +
        '快捷方式或空的 Jarvis 组目录仍残留，可能指向旧位置。');
      if not WizardSilent then
        MsgBox('警告：旧快捷方式未能删除，安装继续；已取消或' +
          '去重的快捷方式或空的 Jarvis 组目录仍残留（文件被锁' +
          '或公共位置无权限），请手动删除桌面/开始菜单里的 ' +
          'Jarvis 快捷方式与空的 Jarvis 组目录。',
          mbError, MB_OK);
    end;
    { 静默安装时用户看不到向导页；最终位置与选择原因必须落盘可查。
      说明每次安装恒刷新（第六十一批 C，同 PS1 面与 install-info.json
      32C 口径）：此前只在回退时写，回退装后 D 盘恢复再正常覆盖，
      旧说明仍称程序/数据在回退位置；换面覆盖同理留陈旧说明。 }
    SetArrayLength(Notes, 5);
    if ProgramFallback then
      Notes[0] := '程序目录因 D 盘不可用已改到：'
    else
      Notes[0] := '本次安装的程序目录：';
    Notes[1] := DirForDisplay(ResolvedAppDir);
    Notes[2] := '数据目录：' + DirForDisplay(ResolvedDataDir);
    if DataFallback and (DataDirProblem <> '') then
      Notes[3] := '数据目录说明：' + DataDirProblem
    else
      Notes[3] := '数据目录已按上面的位置写入；安装器没有自动回退到 C 盘。';
    Notes[4] := '数据目录还记录在程序目录下的 data-dir.txt。';
    if not SaveStringsToUTF8File(ExpandConstant('{app}') + '\安装位置说明.txt', Notes, False) then
      MarkerWriteFailed := MarkerWriteFailed + '安装位置说明.txt' + #13#10;
    { marker 写失败汇总警告（第一百一十一批 C）：点名失败文件与
      陈旧 marker 后果，警告继续不阻断，静默只记日志。 }
    if MarkerWriteFailed <> '' then
    begin
      Log('警告：写入安装标记失败，安装继续；以下文件未能写入：' + #13#10 + MarkerWriteFailed +
        'data-dir.txt 若仍是旧内容，启动/升级/卸载会认旧数据目录。');
      if not WizardSilent then
        MsgBox('警告：写入安装标记失败，安装继续；以下文件未能写入：' + #13#10 + MarkerWriteFailed + #13#10 +
          'data-dir.txt 若仍是旧内容，启动/升级/卸载会认旧数据目录，' +
          '账号与模型 Key 看似丢失；切勿以为已指向本次数据目录，' +
          '请检查杀毒软件隔离区与程序目录权限后重新安装。',
          mbError, MB_OK);
    end;
  end;
end;

{ 卸载时删应用自有文件：被占用/权限不足只记日志并登记残留，绝不 Abort。
  典型场景是 run\instance.lock 仍被残留进程持有——不能因为一个锁文件让整个
  卸载失败退出非 0，也不能因此跳过其余文件。 }
function TryDeleteOwnedFile(const Path: String): Boolean;
begin
  Result := True;
  if not FileExists(Path) then
    Exit;
  if DeleteFile(Path) then
    Exit;
  Log('卸载：无法删除 ' + Path + '（可能仍被占用），继续清理其余项。');
  if UninstallResidue <> '' then
    UninstallResidue := UninstallResidue + #13#10;
  UninstallResidue := UninstallResidue + Path;
  Result := False;
end;

{ 同上，用于 licenses\ 这类目录。DelTree 部分失败时返回 False，目录仍存在。 }
function TryDeleteOwnedDir(const Dir: String): Boolean;
begin
  Result := True;
  if not DirExists(Dir) then
    Exit;
  DelTree(Dir, True, True, True);
  if not DirExists(Dir) then
    Exit;
  Log('卸载：目录未能完全删除 ' + Dir + '（可能有文件仍被占用），继续清理其余项。');
  if UninstallResidue <> '' then
    UninstallResidue := UninstallResidue + #13#10;
  UninstallResidue := UninstallResidue + Dir + '\*';
  Result := False;
end;

{ 卸载期空组目录删除（第一百一十八批 C，同 NSI 卸载宏空组
  复核与 zip 手动卸载指引删空组文件夹口径；117C 只修安装期
  opt-out/去重空组目录）：已知链此前只靠 UninstallDelete
  的 dirifempty 删组目录，usPostUninstall 复核重试删链后组
  目录变空也无人再删，空删失败更不进残留清单，空 Jarvis
  组残留开始菜单而卸载报成功。空才删，删后仍在且仍空登记
  UninstallResidue 点名告知（静默写日志）；目录非空（用户
  自加件）不删不误报，删后被放入文件亦不误报。 }
procedure TryDeleteOwnedEmptyDir(const Path: String);
begin
  if DirExists(Path) and (not DataDirHasContent(Path)) then
  begin
    RemoveDir(Path);
    if DirExists(Path) and (not DataDirHasContent(Path)) then
    begin
      Log('卸载：空的 Jarvis 组目录未能删除 ' + Path +
          '（可能仍被占用或无权限），继续清理其余项。');
      if UninstallResidue <> '' then
        UninstallResidue := UninstallResidue + #13#10;
      UninstallResidue := UninstallResidue + Path +
        '（空的 Jarvis 组目录）';
    end;
  end;
end;

{ 卸载后程序目录清单外残留扫描（第一百一十九批 C，同 NSI
  整树删后复核与 zip 手动卸载指引确认程序目录已删口径；
  98C 只闭 NSI/zip 两面）：Inno 只删安装清单文件与
  UninstallDelete 列明集，清单外运行残留——purge_pycache
  失败留下的 __pycache__ 树（[UninstallRun] 忽略退出码、
  脚本自身吞 rmtree 错误）、非空的 logs/data/plugins
  （dirifempty 只删空目录）、被锁的 bootstrap.log/
  data-dir.txt——留在程序目录里无人告知，快捷方式与登记
  已删、残留成无入口孤儿而卸载报成功。usPostUninstall
  残留汇总前扫描程序目录顶层，只排除卸载器本体文件
  unins000.exe/.dat（Inno 在本步之后自删，含之则每次
  卸载必误报），其余仍在的顶层名登记 UninstallResidue
  点名告知（静默写日志）；只告知不删除，清单外可能是
  用户自加件，绝不替用户删。 }
procedure RegisterAppTreeResidue;
var
  FindRec: TFindRec;
  Names: String;
begin
  Names := '';
  if FindFirst(ExpandConstant('{app}') + '\*', FindRec) then
  begin
    try
      repeat
        if (FindRec.Name <> '.') and (FindRec.Name <> '..') and
           (FindRec.Name <> 'unins000.exe') and
           (FindRec.Name <> 'unins000.dat') then
        begin
          if Names <> '' then
            Names := Names + '、';
          Names := Names + FindRec.Name;
        end;
      until not FindNext(FindRec);
    finally
      FindClose(FindRec);
    end;
  end;
  if Names <> '' then
  begin
    Log('卸载：程序目录仍有残留：' + ExpandConstant('{app}') +
        '（' + Names + '），继续清理其余项。');
    if UninstallResidue <> '' then
      UninstallResidue := UninstallResidue + #13#10;
    UninstallResidue := UninstallResidue + ExpandConstant('{app}') +
      '（程序目录仍有残留，请手动删除：' + Names + '）';
  end;
end;

{ 卸载登记哨兵删除跟踪（第一百零七批 C）：删不掉登记清单并记
  日志，返回原结果供调用方决定是否报「已清理」。 }
function TrackUninstallRegDelete(const Ok: Boolean;
  const What: String): Boolean;
begin
  Result := Ok;
  if Ok then
    Exit;
  Log('卸载：警告：以下注册表登记未能删除：' + What +
      '，继续清理其余项。');
  if UninstallRegResidue <> '' then
    UninstallRegResidue := UninstallRegResidue + #13#10;
  UninstallRegResidue := UninstallRegResidue + What;
end;

{ 卸载一开始就把「本实例自己的」数据目录读出来：等到 usPostUninstall 时
  程序目录下的 data-dir.txt 已被 UninstallDelete 删掉，读不到就只剩 C 盘默认路径。

  归属判定（P1）：同一 AppId 全机只有一条卸载键，多副本时键里的 InstallLocation /
  DataDir 会被后装的那份改写。所以只有两种证据能认定数据目录属于本副本：
    1) 本实例安装目录下的 data-dir.txt —— 安装时写进安装目录，天然按副本隔离；
    2) 键里的 InstallLocation 与本实例安装目录相同（同目录升级）时登记的 DataDir。
  两条都不成立就视为「不是我的」：所有数据目录与旧默认位置的清理一律跳过。
  宁可留下残留，也不能删到别的实例。 }
function InitializeUninstall: Boolean;
var
  Marker: String;
  RegDir: String;
  RegInstall: String;
  StopCode: Integer;
  CertCode: Integer;
begin
  Result := True;
  { 卸载与安装/升级共用同一产品互斥（第二十八批 C）：删树时另一
    安装不得并发写同一棵树，反之亦然。静默卸载不弹框直接退出。 }
  if not AcquireSetupMutex then
  begin
    if not UninstallSilent then
      MsgBox(SetupMutexErrorMsg, mbError, MB_OK);
    Result := False;
    Exit;
  end;
  { 停服失败中止卸载（第九十六批 C，同 NSI 卸载 JarvisStopRunning
    Abort 与三面安装/升级停不干净中止口径）：此前本面只在
    usUninstall 警告后继续删树，静默卸载更跳过该检查
    （[UninstallRun] stop 忽略退出码），锁文件残骸/能直接登录的
    残留之上仍报卸载成功。stop 超时后强杀并复查匹配进程与已知
    端口，仍占用退出码为 1；停不干净在此中止、未删除任何文件，
    请先退出托盘再重试。runtime 缺失（半删安装）跳过，同 NSI；
    静默卸载不弹框、同样中止。 }
  if FileExists(ExpandConstant('{app}\runtime\python.exe')) then
  begin
    if (not Exec(ExpandConstant('{app}\runtime\python.exe'),
            '-m src.desktop stop --root "' + ExpandConstant('{app}') + '" --timeout 10',
            ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, StopCode)) or
       (StopCode <> 0) then
    begin
      if not UninstallSilent then
        MsgBox('卸载已中止：正在运行的贾维斯未能停干净，继续删树会留下被锁残骸。' + #13#10#13#10 +
               '未删除任何文件。请先退出托盘图标里的贾维斯，再重新运行卸载。',
               mbError, MB_OK);
      Result := False;
      Exit;
    end;
  end;
  { 移除自有测试证书失败中止卸载（第九十九批 C，同 NSI 卸载证书
    Abort 与停服失败中止口径）：此前本面只在 [UninstallRun] 跑
    移除且忽略退出码，NSI 面只警告继续——移除失败时自签名证书
    仍被本机信任，移除工具又随程序树被删，卸载仍报成功。工具
    与 .cer 同在才校验（半删安装跳过，同 NSI）；无所有权记录时
    工具本身退出 0 不删任何证书。失败在此中止、未删除任何
    文件，请先手动移除确认成功再重试；静默卸载不弹框、同样
    中止。[UninstallRun] 的移除为幂等复跑（记录已清退出 0）。 }
  if FileExists(ExpandConstant('{app}\signing\trust-jarvis-signing.ps1')) and
     FileExists(ExpandConstant('{app}\signing\Jarvis-CodeSigning.cer')) then
  begin
    if (not Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
            '-NoProfile -ExecutionPolicy Bypass -File "' +
            ExpandConstant('{app}\signing\trust-jarvis-signing.ps1') +
            '" -Action Remove -Yes',
            ExpandConstant('{app}\signing'), SW_HIDE,
            ewWaitUntilTerminated, CertCode)) or
       (CertCode <> 0) then
    begin
      if not UninstallSilent then
        MsgBox('卸载已中止：移除自有测试证书失败，证书可能仍被本机信任。' + #13#10#13#10 +
               '未删除任何文件。请先运行程序目录 signing 下的' +
               '「移除测试证书.cmd」确认移除成功，再重新运行卸载。',
               mbError, MB_OK);
      Result := False;
      Exit;
    end;
  end;
  UninstallResidue := '';
  UninstallRegResidue := '';
  Marker := ReadDataDirMarker(ExpandConstant('{app}') + '\data-dir.txt');
  if Marker = '' then
  begin
    RegInstall := '';
    if not RegQueryStringValue(HKCU, UninstallKeyPath, 'InstallLocation', RegInstall) then
      RegQueryStringValue(HKLM, UninstallKeyPath, 'InstallLocation', RegInstall);
    RegDir := RegisteredDataDir(ExpandConstant('{app}'));
    if (RegInstall <> '') and
       SameDir(RegInstall, ExpandConstant('{app}')) and
       (RegDir <> '') then
      Marker := RegDir;
    if Marker = '' then
      Marker := CrossFaceDataDir(ExpandConstant('{app}'));
  end;
  UninstallDataDirOwned := (Marker <> '') and DirExists(Marker);
  if UninstallDataDirOwned then
    UninstallDataDir := Marker
  else
  begin
    UninstallDataDir := '';
    Log('卸载：无法确认数据目录属于当前安装副本（无 data-dir.txt，且卸载键 ' +
        'InstallLocation 不指向 ' + ExpandConstant('{app}') + '）；' +
        '跳过所有数据目录与旧默认位置的清理。');
  end;
end;

{ 删除某个目录下的启动探针临时文件（.jarvis-startup-probe-*）。
  只在调用方已确认归属的目录里调用；Dir 为空或不存在时直接返回 0。 }
function DeleteStartupProbes(const Dir: String): Integer;
var
  FindRec: TFindRec;
  Pattern: String;
begin
  Result := 0;
  if (Dir = '') or (not DirExists(Dir)) then
    Exit;
  Pattern := Dir + '\.jarvis-startup-probe-*';
  if not FindFirst(Pattern, FindRec) then
    Exit;
  repeat
    { 16 = FILE_ATTRIBUTE_DIRECTORY；同名目录不动。 }
    if (FindRec.Attributes and 16) = 0 then
    begin
      { 删后显性化（第一百零一批 C）：裸 DeleteFile 失败静默，
        探针残留卸载仍报成功；改走 TryDeleteOwnedFile 登记
        UninstallResidue，usPostUninstall 点名告知。 }
      if TryDeleteOwnedFile(Dir + '\' + FindRec.Name) then
        Result := Result + 1;
    end;
  until not FindNext(FindRec);
  FindClose(FindRec);
end;

{ bootstrap.log 轮转族删除（第六十八批 C）：本体 + .1/.2 轮转件 +
  .lock 写锁 + .rolltmp-* 强杀残件，同 UninstallDelete 程序目录
  口径。只删文件不动同名目录。 }
procedure DeleteBootstrapLogFamily(const LogsDir: String);
var
  FindRec: TFindRec;
begin
  if (LogsDir = '') or (not DirExists(LogsDir)) then
    Exit;
  { 删后显性化（第一百零一批 C，同探针）：裸 DeleteFile 失败
    静默，含堆栈/路径的日志残留卸载仍报成功；改走
    TryDeleteOwnedFile 登记残留清单点名告知。 }
  TryDeleteOwnedFile(LogsDir + '\bootstrap.log');
  TryDeleteOwnedFile(LogsDir + '\bootstrap.log.1');
  TryDeleteOwnedFile(LogsDir + '\bootstrap.log.2');
  TryDeleteOwnedFile(LogsDir + '\bootstrap.log.lock');
  if FindFirst(LogsDir + '\bootstrap.log.rolltmp-*', FindRec) then
  begin
    repeat
      if (FindRec.Attributes and 16) = 0 then
        TryDeleteOwnedFile(LogsDir + '\' + FindRec.Name);
    until not FindNext(FindRec);
    FindClose(FindRec);
  end;
end;

{ _is1 卸载键双 hive 同目录清理（第四十五批 C，同 NSI 卸载
  42C 口径）：Inno 只删本 hive 的卸载键，_is1 双 hive 同指本
  目录（单用户+全机两装同目录）时另一 hive 留孤儿入口指向已
  删目录。InstallLocation 指向本目录才整键删；空
  InstallLocation 不是本副本证据，以 UninstallString 指向本
  目录 unins000.exe 为据才删，指向别处绝不动。 }
procedure CleanIs1UninstallKey(RootKey: Integer);
var
  Dir: String;
  UninstallStr: String;
  DataVal: String;
  HiveName: String;
begin
  { 残留清单点名蜂巢（第一百零七批 C），用户才知道手动删哪处。 }
  if RootKey = HKCU then
    HiveName := 'HKCU'
  else
    HiveName := 'HKLM';
  Dir := '';
  RegQueryStringValue(RootKey, UninstallKeyPath, 'InstallLocation', Dir);
  if (Dir <> '') and SameDir(Dir, ExpandConstant('{app}')) then
    TrackUninstallRegDelete(RegDeleteKeyIncludingSubkeys(RootKey, UninstallKeyPath),
      HiveName + '\' + UninstallKeyPath + ' 卸载键')
  else if Dir = '' then
  begin
    UninstallStr := '';
    RegQueryStringValue(RootKey, UninstallKeyPath,
      'UninstallString', UninstallStr);
    if (UninstallStr = '"' + ExpandConstant('{app}') +
          '\unins000.exe"') or
       (UninstallStr = ExpandConstant('{app}') + '\unins000.exe') then
      TrackUninstallRegDelete(RegDeleteKeyIncludingSubkeys(RootKey, UninstallKeyPath),
        HiveName + '\' + UninstallKeyPath + ' 卸载键')
    else if UninstallStr = '' then
    begin
      { 旧版全机安装造的 DataDir-only 孤儿键（第六十九批 C）：
        无 InstallLocation/UninstallString 时 DataDir 任何一面都
        读不到（RegisteredDataDir 同目录守卫），只删该值不清键内
        其它内容，不会让另一份副本的入口变孤儿。 }
      DataVal := '';
      if RegQueryStringValue(RootKey, UninstallKeyPath,
           'DataDir', DataVal) and (DataVal <> '') then
        TrackUninstallRegDelete(RegDeleteValue(RootKey, UninstallKeyPath, 'DataDir'),
          HiveName + '\' + UninstallKeyPath + ' 的 DataDir 值');
    end;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Parent: String;
  Candidates: TArrayOfString;
  Listing: String;
  Dir: String;
  ExistingCount: Integer;
  RemainingData: String;
  I, J: Integer;
  Duplicate: Boolean;
  HadCompliance: Boolean;
  CrossRegDir: String;
  AutoCmd: String;
begin
  if CurUninstallStep = usUninstall then
  begin
    { 停服已在 InitializeUninstall fail-closed 校验（第九十六批 C，
      停不干净中止、零删除）；[UninstallRun] 的 stop 为幂等复跑。 }
    { 合规材料与运行锁随程序一并移除。删除在 UninstallDelete 之前先做一遍：
      被占用时 DeleteFile/DelTree 只返回 False，我们登记到 UninstallResidue 并
      继续删其余项，卸载整体仍然成功（退出码不受影响）。 }
    { 跨面登记清理（第二十五批 C）：只删指向本目录的登记——LIUHAO
      InstallDir 双 hive 与 NSIS 卸载键。指向别处是另一份副本的入口，
      删掉会让它变孤儿；指向本目录不清，卸载后留孤儿入口/残留登记，
      后续安装会被已删目录误挡。沙箱异 GUID 不碰真实登记。 }
    if IsProductAppId then
    begin
      CrossRegDir := '';
      if RegQueryStringValue(HKCU, 'Software\LIUHAO GLOBAL\Jarvis',
           'InstallDir', CrossRegDir) and
         SameDir(CrossRegDir, ExpandConstant('{app}')) then
      begin
        TrackUninstallRegDelete(RegDeleteValue(HKCU, 'Software\LIUHAO GLOBAL\Jarvis',
            'InstallDir'),
          'HKCU\Software\LIUHAO GLOBAL\Jarvis 的 InstallDir 值');
        RegDeleteValue(HKCU, 'Software\LIUHAO GLOBAL\Jarvis', 'Version');
        RegDeleteValue(HKCU, 'Software\LIUHAO GLOBAL\Jarvis', 'DataDir');
      end;
      CrossRegDir := '';
      if RegQueryStringValue(HKLM, 'Software\LIUHAO GLOBAL\Jarvis',
           'InstallDir', CrossRegDir) and
         SameDir(CrossRegDir, ExpandConstant('{app}')) then
      begin
        TrackUninstallRegDelete(RegDeleteValue(HKLM, 'Software\LIUHAO GLOBAL\Jarvis',
            'InstallDir'),
          'HKLM\Software\LIUHAO GLOBAL\Jarvis 的 InstallDir 值');
        RegDeleteValue(HKLM, 'Software\LIUHAO GLOBAL\Jarvis', 'Version');
        RegDeleteValue(HKLM, 'Software\LIUHAO GLOBAL\Jarvis', 'DataDir');
      end;
      CrossRegDir := '';
      if RegQueryStringValue(HKLM,
           'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
           'InstallLocation', CrossRegDir) and
         SameDir(CrossRegDir, ExpandConstant('{app}')) then
        TrackUninstallRegDelete(RegDeleteKeyIncludingSubkeys(HKLM,
            'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis'),
          'HKLM\Software\Microsoft\Windows\CurrentVersion\' +
            'Uninstall\Jarvis 卸载键')
      else if (CrossRegDir = '') and
         RegQueryStringValue(HKLM,
           'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
           'UninstallString', CrossRegDir) and
         ((CrossRegDir = '"' + ExpandConstant('{app}') +
             '\Uninstall-Jarvis.exe"') or
          (CrossRegDir = ExpandConstant('{app}') +
             '\Uninstall-Jarvis.exe')) then
        { 空 InstallLocation 不是本副本证据（同 NSI 40C 口径）：
          旧登记无 InstallLocation 时以 UninstallString 指向本
          目录卸载器为据才删，指向别处绝不动，不留孤儿入口。 }
        TrackUninstallRegDelete(RegDeleteKeyIncludingSubkeys(HKLM,
            'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis'),
          'HKLM\Software\Microsoft\Windows\CurrentVersion\' +
            'Uninstall\Jarvis 卸载键');
      { 旧 32 位视图登记同清（第七十七批 C）：旧 NSI 装的卸载项
        与 HKLM LIUHAO 登记在 WOW6432Node，只清原生视图留孤儿
        入口指向已删目录。只删指向本目录的，空 InstallLocation
        以 UninstallString 指向本目录卸载器为据，同 40C 口径。 }
      CrossRegDir := '';
      if RegQueryStringValue(HKLM32,
           'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
           'InstallLocation', CrossRegDir) and
         SameDir(CrossRegDir, ExpandConstant('{app}')) then
        TrackUninstallRegDelete(RegDeleteKeyIncludingSubkeys(HKLM32,
            'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis'),
          'HKLM 旧 32 位视图\Software\Microsoft\Windows\' +
            'CurrentVersion\Uninstall\Jarvis 卸载键')
      else if (CrossRegDir = '') and
         RegQueryStringValue(HKLM32,
           'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis',
           'UninstallString', CrossRegDir) and
         ((CrossRegDir = '"' + ExpandConstant('{app}') +
             '\Uninstall-Jarvis.exe"') or
          (CrossRegDir = ExpandConstant('{app}') +
             '\Uninstall-Jarvis.exe')) then
        TrackUninstallRegDelete(RegDeleteKeyIncludingSubkeys(HKLM32,
            'Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis'),
          'HKLM 旧 32 位视图\Software\Microsoft\Windows\' +
            'CurrentVersion\Uninstall\Jarvis 卸载键');
      CrossRegDir := '';
      if RegQueryStringValue(HKLM32, 'Software\LIUHAO GLOBAL\Jarvis',
           'InstallDir', CrossRegDir) and
         SameDir(CrossRegDir, ExpandConstant('{app}')) then
      begin
        TrackUninstallRegDelete(RegDeleteValue(HKLM32, 'Software\LIUHAO GLOBAL\Jarvis',
            'InstallDir'),
          'HKLM 旧 32 位视图\Software\LIUHAO GLOBAL\Jarvis 的 ' +
            'InstallDir 值');
        RegDeleteValue(HKLM32, 'Software\LIUHAO GLOBAL\Jarvis',
          'Version');
        RegDeleteValue(HKLM32, 'Software\LIUHAO GLOBAL\Jarvis',
          'DataDir');
      end;
    end;
    HadCompliance :=
      FileExists(ExpandConstant('{app}\THIRD-PARTY-NOTICES.txt')) or
      DirExists(ExpandConstant('{app}\licenses')) or
      FileExists(ExpandConstant('{app}\sbom-cyclonedx.json')) or
      FileExists(ExpandConstant('{app}\LICENSE'));
    TryDeleteOwnedDir(ExpandConstant('{app}\licenses'));
    TryDeleteOwnedFile(ExpandConstant('{app}\LICENSE'));
    TryDeleteOwnedFile(ExpandConstant('{app}\THIRD-PARTY-NOTICES.txt'));
    TryDeleteOwnedFile(ExpandConstant('{app}\sbom-cyclonedx.json'));
    TryDeleteOwnedFile(ExpandConstant('{app}\run\instance.lock'));
    { 如实告知：许可义务在分发环节已经履行，完整清单仍可从发布页获取，
      别让用户以为删掉就再也查不到。静默卸载不弹窗。 }
    if (not UninstallSilent) and HadCompliance then
      MsgBox('许可证与第三方声明随程序一并移除：' + #13#10 +
             ExpandConstant('{app}') + #13#10 + #13#10 +
             'licenses\、THIRD-PARTY-NOTICES.txt、sbom-cyclonedx.json 与 LICENSE 已删除。' + #13#10 +
             '这些材料在分发时已随安装包提供；完整清单仍可在发布页获取，' +
             '源码与许可证文本在仓库长期公开。',
             mbInformation, MB_OK);

    { 运行痕迹只在本实例自己的数据目录里清（放在停进程之后、文件删除之前）：
      run\instance.json 含 pid 与地址，config\current_url.txt 记录控制台地址，
      .jarvis-startup-probe-* 是启动探针临时文件。归属未确认就一个都不碰。 }
    if UninstallDataDirOwned and DirExists(UninstallDataDir) then
    begin
      { 删后显性化（第一百零一批 C，同第一百批 C 免密凭据族）：
        此前裸 DeleteFile 返回值被忽略、不登记残留，痕迹被锁
        （桌面壳/杀毒占用）残留时卸载仍报成功，「上次怎么
        登录、数据在哪」仍写在磁盘上。改走 TryDeleteOwnedFile
        登记 UninstallResidue 点名告知（静默写日志）。 }
      TryDeleteOwnedFile(UninstallDataDir + '\run\instance.json');
      TryDeleteOwnedFile(UninstallDataDir + '\config\current_url.txt');
      DeleteStartupProbes(UninstallDataDir);
      { 本机免密登录凭据族（第七十一批 C）：desktop\auto-login.bin 是
        DPAPI 加密的登录口令、auto-login-consent.json 是免密同意记录，
        启动时 bootstrap 凭此免密直登；.tmp 为写盘中途强杀残件（
        auto-login.tmp 同为 DPAPI 密文）。此前卸载不删这一族，保留
        数据目录（默认/静默默认）重装即静默恢复免密登录，与下方
        「仍需重装后重新登录」承诺矛盾。无条件同删（静默卸载同样，
        不挂删数据询问）；数据本体其余部分照常保留。 }
      { 删后显性化（第一百批 C，同 NSI 删后复核与 zip 指引复核门）：
        此前四处裸 DeleteFile 返回值被忽略、不登记残留，凭据被锁
        （桌面壳/杀毒占用）残留时卸载仍报成功，保留数据重装即
        静默恢复免密登录，与下方「仍需重装后重新登录」承诺矛盾。
        改走 TryDeleteOwnedFile：删不掉登记 UninstallResidue，
        usPostUninstall 残留清单点名告知（静默卸载写日志）。 }
      TryDeleteOwnedFile(UninstallDataDir + '\desktop\auto-login.bin');
      TryDeleteOwnedFile(UninstallDataDir + '\desktop\auto-login.tmp');
      TryDeleteOwnedFile(UninstallDataDir + '\desktop\auto-login-consent.json');
      TryDeleteOwnedFile(UninstallDataDir + '\desktop\auto-login-consent.tmp');
      { bootstrap.log 与 desktop.json 在旧默认数据目录的上一级（%LOCALAPPDATA%\Jarvis）。
        只有本实例的数据目录**就是**旧默认位置时才清，否则属于别的副本。 }
      if SameDir(UninstallDataDir, ExpandConstant('{#LegacyDataDir}')) then
      begin
        DeleteBootstrapLogFamily(ExpandConstant('{localappdata}\Jarvis\logs'));
        TryDeleteOwnedFile(ExpandConstant('{localappdata}\Jarvis\desktop.json'));
      end;
    end;
  end;

  if CurUninstallStep = usPostUninstall then
  begin
    { _is1 双 hive 同目录清理（第四十五批 C）：沙箱异 GUID 不碰
      真实登记，本 hive 键 Inno 自删、另一 hive 同指本目录的
      孤儿入口在此清掉。 }
    if IsProductAppId then
    begin
      CleanIs1UninstallKey(HKCU);
      CleanIs1UninstallKey(HKLM);
    end;
    { 自启孤儿兜底清扫（第二十九批 C）：关自启走 [UninstallRun] 的
      runtime python autostart disable，runtime 缺失/被杀毒隔离/禁用
      失败时 HKCU Run 的 JarvisAIOS 仍指向已删程序树，每次登录报错。
      产品入口已跑完仍在、且命令确实指向本安装目录时才删该值；
      指向别处（另一份副本）绝不动。静默卸载同样清。 }
    AutoCmd := '';
    if RegQueryStringValue(HKCU,
         'Software\Microsoft\Windows\CurrentVersion\Run',
         'JarvisAIOS', AutoCmd) and
       (Pos(Lowercase(ExpandConstant('{app}') + '\'),
          Lowercase(AutoCmd)) <= 2) and
       (Pos(Lowercase(ExpandConstant('{app}') + '\'),
          Lowercase(AutoCmd)) >= 1) then
    begin
      if TrackUninstallRegDelete(RegDeleteValue(HKCU,
             'Software\Microsoft\Windows\CurrentVersion\Run',
             'JarvisAIOS'),
           'HKCU\Software\Microsoft\Windows\CurrentVersion\Run ' +
             '的 JarvisAIOS 自启值') then
        Log('卸载：已清理指向本安装目录的自启残留 JarvisAIOS。');
    end;
    { 升级环境值删后复核（第一百一十批 C，108C 遗留）：三值此前
      只靠 Registry uninsdeletevalue 删除、无复核，未盖章构建
      更不带信任锚两条目，跨面残留从不看；注册表 ACL/策略拒绝
      时旧备份根/旧信任锚仍生效、新进程继续继承、重装可能静默
      指向旧渠道而卸载报成功。残留汇总前逐个复核：仍在的重试
      删除，删不掉登记 UninstallRegResidue 点名告知（静默写
      日志）；只查存在的值，缺值不误报。沙箱异 GUID 不碰真实值。 }
    if IsProductAppId then
    begin
      if RegValueExists(HKCU, 'Environment', 'JARVIS_UPGRADE_BACKUP_ROOT') then
        TrackUninstallRegDelete(RegDeleteValue(HKCU, 'Environment', 'JARVIS_UPGRADE_BACKUP_ROOT'),
          'HKCU\Environment 的 JARVIS_UPGRADE_BACKUP_ROOT 值');
      if RegValueExists(HKCU, 'Environment', 'JARVIS_UPGRADE_PUBLIC_KEY') then
        TrackUninstallRegDelete(RegDeleteValue(HKCU, 'Environment', 'JARVIS_UPGRADE_PUBLIC_KEY'),
          'HKCU\Environment 的 JARVIS_UPGRADE_PUBLIC_KEY 值');
      if RegValueExists(HKCU, 'Environment', 'JARVIS_UPGRADE_MANIFEST_URL') then
        TrackUninstallRegDelete(RegDeleteValue(HKCU, 'Environment', 'JARVIS_UPGRADE_MANIFEST_URL'),
          'HKCU\Environment 的 JARVIS_UPGRADE_MANIFEST_URL 值');
    end;
    { 已知快捷方式删后复核（第一百零二批 C，同第一百/一百零一批 C
      删后显性化）：已知链此前只靠 UninstallDelete/Icons 清单
      删除，被锁/无权限（单用户卸载删公共位置）时 Inno 只记日志、
      不进残留清单，死链指向已删程序树而卸载仍报成功。残留清单
      报告前对双位置全集走 TryDeleteOwnedFile 复核：仍在的重试
      删除，删不掉登记 UninstallResidue 点名告知（静默写日志）。
      组目录空删失败自第一百一十八批 C 起同列告知（见下），
      非空组目录仍属用户自加件保留口径、不误报。 }
    TryDeleteOwnedFile(ExpandConstant('{userdesktop}\Jarvis.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{userdesktop}\Jarvis · 贾维斯.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{commondesktop}\Jarvis.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{commondesktop}\Jarvis · 贾维斯.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{userprograms}\Jarvis.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{userprograms}\Jarvis\Jarvis.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{userprograms}\Jarvis\使用说明.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{userprograms}\Jarvis\许可证与合规材料（离线）.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{userprograms}\Jarvis\收集诊断信息（离线）.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{userprograms}\Jarvis\测试证书工具（安装信任）.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{userprograms}\Jarvis\测试证书工具（移除信任）.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{userprograms}\Jarvis\卸载 Jarvis.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{userprograms}\Jarvis\Jarvis · 贾维斯.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{userprograms}\Jarvis\卸载 Jarvis · 贾维斯.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{commonprograms}\Jarvis.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{commonprograms}\Jarvis\Jarvis.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{commonprograms}\Jarvis\使用说明.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{commonprograms}\Jarvis\许可证与合规材料（离线）.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{commonprograms}\Jarvis\收集诊断信息（离线）.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{commonprograms}\Jarvis\测试证书工具（安装信任）.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{commonprograms}\Jarvis\测试证书工具（移除信任）.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{commonprograms}\Jarvis\卸载 Jarvis.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{commonprograms}\Jarvis\Jarvis · 贾维斯.lnk'));
    TryDeleteOwnedFile(ExpandConstant('{commonprograms}\Jarvis\卸载 Jarvis · 贾维斯.lnk'));
    { 卸载期空组目录再删（第一百一十八批 C）：已知链复核重试
      删净后组目录才变空，UninstallDelete 的 dirifempty 早
      已跑过；双位置空组目录在此再删一次，仍在且仍空登记
      残留清单点名告知，非空（用户自加件）不删不误报。 }
    TryDeleteOwnedEmptyDir(ExpandConstant('{userprograms}\Jarvis'));
    TryDeleteOwnedEmptyDir(ExpandConstant('{commonprograms}\Jarvis'));
    { 程序目录清单外残留扫描（第一百一十九批 C）：已知链与
      空组目录复核后、残留汇总前扫程序目录顶层，清单外
      运行残留仍在即登记残留清单点名告知，只告知不删除。 }
    RegisterAppTreeResidue;
    { 应用自有残留清单：删不掉的文件已经跳过，其余内容照常清理完。
      静默卸载只写日志；交互模式额外告知，并说明重启后通常会自动清除。 }
    if UninstallResidue <> '' then
    begin
      Log('卸载：以下应用自有文件/目录未能立即删除（可能仍被占用），' +
          '已继续清理其余项：' + #13#10 + UninstallResidue);
      if not UninstallSilent then
        MsgBox('以下文件这次没能删掉（可能仍被占用）：' + #13#10 + #13#10 +
               UninstallResidue + #13#10 + #13#10 +
               '卸载已完成，其余内容不受影响；重启后一般会自动清除，' +
               '仍残留时可手动删除。', mbInformation, MB_OK);
    end;
    { 卸载登记残留汇总（第一百零七批 C）：文件残留清单之后、
      静默退出之前报告，静默卸载同样记日志；登记不会重启自清，
      须点明孤儿入口后果与手动删除，不沿用文件残留的重启口径。 }
    if UninstallRegResidue <> '' then
    begin
      Log('卸载：警告：以下注册表登记未能删除，应用和功能可能仍' +
          '显示指向已删目录的孤儿入口，升级环境残留的旧备份根/' +
          '旧信任锚仍生效：' + #13#10 +
          UninstallRegResidue);
      if not UninstallSilent then
        MsgBox('警告：以下注册表登记未能删除：' + #13#10 + #13#10 +
               UninstallRegResidue + #13#10 + #13#10 +
               '应用和功能可能仍显示指向已删目录的孤儿入口，自启' +
               '残留可能每次登录报错，升级环境残留的旧备份根/旧' +
               '信任锚仍生效、新进程仍会继承；切勿以为已清除，' +
               '请手动删除以上登记。', mbError, MB_OK);
    end;
    { 静默卸载（/SILENT、/VERYSILENT）无法交互：按安全默认保留数据。 }
    if UninstallSilent then
      Exit;

    { 归属未确认时，连「要不要删数据」都不问：问了就等于把别的实例的数据目录
      摆到删除按钮前面。 }
    if not UninstallDataDirOwned then
    begin
      Log('卸载：数据目录归属未确认，跳过数据目录删除询问。');
      Exit;
    end;

    { 可删的只有本实例自己的数据目录。另两个候选（D:\JarvisData、桌面壳根
      %LOCALAPPDATA%\Jarvis）只在确实就是/包含本实例数据目录时才加入，
      跨实例一律不碰。 }
    SetArrayLength(Candidates, 3);
    Candidates[0] := UninstallDataDir;
    if SameDir(UninstallDataDir, 'D:\JarvisData') then
      Candidates[1] := 'D:\JarvisData'
    else
      Candidates[1] := '';
    if IsSameOrChildDir(UninstallDataDir, ExpandConstant('{localappdata}\Jarvis')) then
      Candidates[2] := ExpandConstant('{localappdata}\Jarvis')
    else
      Candidates[2] := '';

    { 危险根候选绝不摆到删除确认前（第一百二十四批 C，同 NSI
      95C 精确根护栏）：旧版装成或登记/marker 被改指盘根/系统
      树/用户目录根时，本面此前照常询问并 DelTree 整棵共享树，
      NSI 面却拒绝询问。危险候选直接剔除并记日志，数据保留。 }
    for I := 0 to 2 do
      if (Candidates[I] <> '') and
         IsDangerousDedicatedDir(Candidates[I]) then
      begin
        Log('卸载：数据目录候选是盘根/系统目录/用户目录根，' +
            '跳过删除询问并保留：' + Candidates[I]);
        Candidates[I] := '';
      end;

    Listing := '';
    ExistingCount := 0;
    for I := 0 to 2 do
      if DirExists(Candidates[I]) and DataDirHasContent(Candidates[I]) then
      begin
        { 去重：同一个目录只列一次（UninstallDataDir 常常就是 D:\JarvisData）。 }
        Duplicate := False;
        for J := 0 to I - 1 do
          if DirExists(Candidates[J]) and SameDir(Candidates[J], Candidates[I]) then
            Duplicate := True;
        if not Duplicate then
        begin
          ExistingCount := ExistingCount + 1;
          Listing := Listing + Candidates[I] + #13#10;
          if SameDir(Candidates[I], ExpandConstant('{localappdata}\Jarvis')) then
            Listing := Listing +
              '    · desktop.json（上次选中的数据目录）、logs\bootstrap.log、' +
              'diagnostics\（诊断包，含配置快照）' + #13#10
          else if ExtractFileName(TrimTrailingSlash(Candidates[I])) = 'JarvisData' then
            Listing := Listing +
              '    · 账号库/会话库/模型库；JWT 签名密钥、模型主密钥、' +
              '账号口令校验材料、模型 Key 密文（如该目录确实登录过）' + #13#10
          else
            Listing := Listing +
              '    · 账号库/会话库/模型库；JWT 签名密钥、模型主密钥、' +
              '账号口令校验材料、模型 Key 密文' + #13#10;
        end;
      end;

    if ExistingCount = 0 then
      Exit;

    { 第一次确认：默认「否」，保留数据是安全默认值。文案必须点名敏感物：
      只说"账号、模型配置与 API Key"会严重低估后果（删掉后无法恢复登录与历史）。 }
    if MsgBox('是否同时删除下面这些数据目录？' + #13#10 + #13#10 + Listing + #13#10 +
              '这些目录里可能有：JWT 签名密钥、模型主密钥、账号口令校验材料、' +
              '模型 Key 密文、对话历史与审计记录。' + #13#10 + #13#10 +
              '选择「否」= 全部保留，以后重装可直接继续使用（仍需重装后重新登录）。' + #13#10 +
              '选择「是」= 进入二次确认，确认后**永久删除，无法恢复**。',
              mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
    begin
      { 第二次确认：不可逆，必须再点一次「是」。 }
      if MsgBox('二次确认：将永久删除以上 ' + IntToStr(ExistingCount) + ' 个目录，且无法恢复。' + #13#10 + #13#10 +
                Listing + #13#10 +
                '确定要删除吗？',
                mbError, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      begin
        RemainingData := '';
        for I := 0 to 2 do
        begin
          Dir := Candidates[I];
          if not DirExists(Dir) then
            Continue;
          { 去重后逐个删：先删 children 再删父目录。 }
          Duplicate := False;
          for J := 0 to I - 1 do
            if DirExists(Candidates[J]) and SameDir(Candidates[J], Dir) and (Candidates[J] <> '') then
              Duplicate := True;
          if Duplicate then
            Continue;
          DelTree(Dir, True, True, True);
          { 删后复核（第九十七批 C，同 NSI/zip 指引）：DelTree 撞锁
            文件返回 False 且目录残留，此前返回值被忽略、用户以为
            JWT 签名密钥/模型主密钥/Key 密文已清除。残留目录登记，
            循环后显性警告点名。 }
          if DirExists(Dir) then
            RemainingData := RemainingData + Dir + #13#10;
          { 只清理 Jarvis 自己的数据根，绝不碰盘符根目录或别的目录。 }
          Parent := ExtractFileDir(TrimTrailingSlash(Dir));
          { 护栏：父目录不是盘符根（'D:\' 只有 3 个字符）。D:\JarvisData 的父目录
            是 'D:\'，RemoveDir 会对整盘调用 —— 必须挡住。 }
          if (Length(Parent) > 3) and
             ((ExtractFileName(TrimTrailingSlash(Dir)) = 'JarvisData') or
              ((ExtractFileName(TrimTrailingSlash(Dir)) = 'data') and
               (ExtractFileName(Parent) = 'Jarvis'))) then
            RemoveDir(Parent);
        end;
        if RemainingData <> '' then
        begin
          Log('卸载：数据目录未能完全删除，仍有残留：' + #13#10 +
              RemainingData);
          MsgBox('数据目录未能完全删除，仍有残留：' + #13#10 + #13#10 +
                 RemainingData + #13#10 +
                 '里面可能仍有 JWT 签名密钥、模型主密钥与模型 Key 密文，' +
                 '切勿以为已清除。请重启电脑后手动删除以上目录。',
                 mbError, MB_OK);
        end;
      end;
    end;
  end;
end;
