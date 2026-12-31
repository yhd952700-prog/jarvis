; Jarvis — NSIS 安装器（Linux 下 makensis 交叉编译）
;
; 版本号唯一来源是 src/version.py 的 APP_VERSION（与 pyproject.toml 镜像一致，
; 见 tests/test_version_consistency.py）。本文件只在顶端留一个注入点
; !define VERSION，构建/打包时由 packaging/inject_installer_version.py
; 按真源重写该行；直接编译可用 makensis /DVERSION=x.y.z 覆盖。
;
; 用法（打包机 Linux）：
;   makensis installer/jarvis-setup.nsi
; （编译期路径按脚本所在目录解析，即 installer/ → ../dist/...）
; 产物：../dist/Jarvis-${VERSION}-Setup.exe（内含 dist/Jarvis-${VERSION} 全树，zlib 压缩）
;
; 安装流程：解压到安装目录 → 运行 Install-Jarvis.ps1 -SkipCopy（数据目录、
; 快捷方式、首次启动均由该脚本负责，与 zip 安装共用同一套逻辑）。
; 卸载：控制面板 → 卸载 Jarvis；只删程序目录，数据目录默认保留。
; 模型 Key：安装器不含任何 Key，用户在首次向导里自己填。
;
; 加固（v1.0，2026-12-06）：注册表旧 InstallDir 不再由 InstallDirRegKey 盲目沿用，
; .onInit 手动校验（三件齐全才沿用）；.onVerifyInstDir 拦截数据目录/盘根/
; 系统目录等危险安装目录（AUDIT2 A2-04 护栏）；卸载递归删目录前先校验
; 目录内确有 Jarvis 标志文件，缺失即中止、不删任何文件；
; 解压后按 diagnostics.py _INSTALL_REQUIRED_ENTRIES 逐项核对，缺失即中止。
; 本文件除顶端 !define VERSION 外不再有任何写死的版本号：其余版本字串
; （Name/OutFile/VI*/图标路径/解压路径/注册表）全部用 ${VERSION} 派生。
; 哈希校验（2026-12-08）：解压后先核 install-manifest.json 在位；逐项 SHA256
; 比对由 Install-Jarvis.ps1 -SkipCopy 执行（NSIS 无原生 SHA256）。
; 可重现打包（Phase 3 repro 线）：makensis 可用 -DVERSION=x.y.z 覆盖版本；
; payload 目录即 ../dist/Jarvis-${VERSION}（由构建脚本组装，Linux 上只做交叉编译，
; 安装树组装在 Windows 构建机完成）。不要再手改文件里的版本字串。

!ifndef VERSION
  !define VERSION "2.0.2"
!endif

!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "FileFunc.nsh"
!include "WordFunc.nsh" ; ${WordFind} 拆 VersionMajor/Minor（86C），缺此 include 裸 makensis 编不过（94C）
!include "WinMessages.nsh"

Name "Jarvis · 贾维斯 ${VERSION}"
OutFile "../dist/Jarvis-${VERSION}-Setup.exe"
InstallDir "D:\Jarvis"
RequestExecutionLevel admin
SetCompressor zlib
ShowInstDetails show
ShowUninstDetails show

VIProductVersion "${VERSION}.0"
; 安装器本体身份三面统一（第八十九批 C，同 ISS [VersionInfo]）：
; 此前本面 ProductName=Jarvis、FileDescription=Jarvis 版本号 安装器、
; LegalCopyright=裸公司名且无 OriginalFilename/InternalName，与 ISS
; 面 Jarvis · 贾维斯/安装程序/Copyright (C) 2026 不一致，资源管理
; 器属性/SmartScreen/清单工具按下载面看到两个产品，改名后也溯源
; 不到原文件名。OriginalFilename 取本面自身 OutFile 名。
VIAddVersionKey "ProductName" "Jarvis · 贾维斯"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "CompanyName" "LIUHAO GLOBAL"
VIAddVersionKey "FileDescription" "Jarvis · 贾维斯 安装程序"
VIAddVersionKey "LegalCopyright" "Copyright (C) 2026 LIUHAO GLOBAL"
VIAddVersionKey "FileVersion" "${VERSION}.0"
VIAddVersionKey "OriginalFilename" "Jarvis-${VERSION}-Setup.exe"
VIAddVersionKey "InternalName" "Jarvis-Setup"

!define MUI_ABORTWARNING
!define MUI_ICON "../dist/Jarvis-${VERSION}/assets/jarvis.ico"
!define MUI_UNICON "../dist/Jarvis-${VERSION}/assets/jarvis.ico"
!define MUI_WELCOMEPAGE_TITLE "安装 Jarvis · 贾维斯 ${VERSION}"
!define MUI_WELCOMEPAGE_TEXT "将把 Jarvis（贾维斯）装到你的电脑上。$\r$\n$\r$\n安装完成后首次启动会弹出设置向导：数据目录 → 管理员账号 → 模型（模型 Key 由你自己填，安装器里没有 Key）。$\r$\n$\r$\n本安装包使用项目自签名证书（签名者：LIUHAO GLOBAL），Windows 可能提示「未知发布者」，点「更多信息」→「仍要运行」即可。安装不会自动导入签名证书、也不静默写信任存储；如需本机信任，装完后主动运行开始菜单「测试证书工具（安装信任）」（/NOSTARTMENU 安装则运行安装目录 signing 下的「信任签名证书.cmd」），核对 SHA-256 指纹并明确确认后才导入当前用户存储。"
!define MUI_FINISHPAGE_TITLE "Jarvis · 贾维斯 ${VERSION} 已安装"
!define MUI_FINISHPAGE_TEXT "安装完成。$\r$\n$\r$\n快捷方式按安装选择创建（开始菜单/桌面均可取消）；关窗口后服务驻留托盘继续运行。数据目录默认在 D:\JarvisData，卸载时默认保留。"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"

; ---- 目录护栏宏（AUDIT2 A2-04）----
; 背景：卸载是 RMDir /r "$INSTDIR" 递归删整树。若安装时误选盘根/系统
; 目录/数据目录/用户目录根，卸载即删整树。安装侧 .onVerifyInstDir 与
; 卸载侧共用下面两个宏拦截；卸载侧另加标志文件校验（见 Uninstall 段）。
; 不改变双安装器分工与证书方案，只加护栏。
Var JarvisGuardDir
; 8.3 短名别名段扫描状态（第一百三十七批 C，见下方扫描宏）。
Var JarvisShortStemLen
Var JarvisShortTildeAt
Var JarvisShortExtLen
Var JarvisShortBad
Var JarvisUninstallRegFailed
Var JarvisLegacyRegDeleteFailed
; 卸载期登记删除失败（第一百零七批 C，106C 遗留镜像）：原生与旧
; 32 位两视图跨面登记、双 hive _is1、自启 Run 值哨兵删除逐个
; 查错误标志，汇总警告+非零退出，不再静默报成功。
Var JarvisUninstallRegDeleteFailed
; 覆盖清根残留清单（第一百一十二批 C）：清根删后逐项复核，
; 残留名收集于此，解压前汇总警告（见安装段清根处）。
Var JarvisOverlayClearResidue
; 卸载器本体写失败（第一百一十三批 C）：WriteUninstaller 写后
; 查错误标志+复核在位，失败警告继续（见安装段写卸载器处）。
Var JarvisUninstallerWriteFailed

; 8.3 短名别名段扫描（第一百三十七批 C，同 ISS
; HasShortNameSegment、zip PS1 Test-HasShortNameSegment）：
; 129C 至 136C 各别名拼写均已进护栏，NTFS 8.3 短名是同一
; 别名的另一拼写且三面零覆盖——PROGRA~1 是 Program Files
; 本身、用户 profile 短名是用户根、DOCUME~1 是文档目录，
; 原始字符串前缀/精确根全认不出，程序目录选短名根、数据/
; 备份选 profile 短名根全放行装进共享根，登记/marker 指
; 短名拼写时卸载照常询问并 RMDir /r 整棵别名树。全串逐段
; 状态扫描：段主干为别名形（1 至 6 字符加波浪号加数字、
; 主干总长不超过 8、可选不超过 3 字符扩展名）即拒——
; MSG 非空弹框中止（安装/卸载程序目录护栏与名字预检），
; MSG 为空直接 Return 不问保留（卸载删数据）。长主干含波
; 浪号数字、波浪号后非数字、长扩展名与段内点/空格合法名
; 不是别名形，规范存量登记不误伤。
!macro JarvisRejectShortNameSegment DIR MSG
  StrLen $R6 ${DIR}
  StrCpy $JarvisShortStemLen 0
  StrCpy $JarvisShortTildeAt 0
  StrCpy $JarvisShortExtLen -1
  StrCpy $JarvisShortBad 0
  ${For} $R3 0 $R6
    StrCpy $R4 ${DIR} 1 $R3
    ${If} $R4 == "\"
    ${OrIf} $R4 == ""
      ${If} $JarvisShortBad == 0
      ${AndIf} $JarvisShortStemLen <= 8
      ${AndIf} $JarvisShortTildeAt >= 2
      ${AndIf} $JarvisShortTildeAt <= 7
      ${AndIf} $JarvisShortTildeAt < $JarvisShortStemLen
      ${AndIf} $JarvisShortExtLen != 0
      ${AndIf} $JarvisShortExtLen <= 3
        !if "${MSG}" != ""
          MessageBox MB_ICONSTOP "${MSG}"
          Abort
        !else
          Return
        !endif
      ${EndIf}
      StrCpy $JarvisShortStemLen 0
      StrCpy $JarvisShortTildeAt 0
      StrCpy $JarvisShortExtLen -1
      StrCpy $JarvisShortBad 0
    ${ElseIf} $JarvisShortExtLen >= 0
      IntOp $JarvisShortExtLen $JarvisShortExtLen + 1
      ${If} $R4 == "."
      ${OrIf} $R4 == " "
        StrCpy $JarvisShortBad 1
      ${EndIf}
    ${ElseIf} $R4 == "."
      StrCpy $JarvisShortExtLen 0
    ${Else}
      IntOp $JarvisShortStemLen $JarvisShortStemLen + 1
      ${If} $R4 == " "
        StrCpy $JarvisShortBad 1
      ${EndIf}
      ${If} $R4 == "~"
        ${If} $JarvisShortTildeAt != 0
          StrCpy $JarvisShortBad 1
        ${Else}
          StrCpy $JarvisShortTildeAt $JarvisShortStemLen
        ${EndIf}
      ${ElseIf} $JarvisShortTildeAt != 0
        ${If} $R4 != "0"
        ${AndIf} $R4 != "1"
        ${AndIf} $R4 != "2"
        ${AndIf} $R4 != "3"
        ${AndIf} $R4 != "4"
        ${AndIf} $R4 != "5"
        ${AndIf} $R4 != "6"
        ${AndIf} $R4 != "7"
        ${AndIf} $R4 != "8"
        ${AndIf} $R4 != "9"
          StrCpy $JarvisShortBad 1
        ${EndIf}
      ${EndIf}
    ${EndIf}
  ${Next}
!macroend

; 共享系统根精确拒绝（第一百三十八批 C，同 ISS 两危险根判定、
; zip PS1 两 Assert 精确根集）：124C/125C 精确根集只列
; profile/文档/桌面/LOCALAPPDATA/APPDATA/TEMP 本身，
; %ProgramData%、profiles 根（$PROFILE 父目录，通常
; C:\Users）与 %PUBLIC%（C:\Users\Public）三面全漏——
; 程序/数据/备份选共享根装进整棵共享树（账号库与 Key 对
; 本机所有用户可读），登记/marker 指共享根时卸载照常询问
; 并 RMDir /r 整树。精确相等即拒：MSG 非空弹框中止（程序
; 目录护栏），MSG 为空直接 Return 不问保留（卸载删数据）；
; 专用子目录（ProgramData\Jarvis、Public\JarvisData）照常
; 放行。环境变量缺失时 ReadEnvStr 为空串，DIR 非空不误拒。
!macro JarvisRejectSharedRootExact DIR MSG
  ReadEnvStr $R7 "ProgramData"
  ReadEnvStr $R8 "PUBLIC"
  ; $PROFILE 父目录即 profiles 根：扫描最后一个反斜杠。
  StrLen $R9 $PROFILE
  StrCpy $R6 0
  ${For} $R3 0 $R9
    StrCpy $R4 $PROFILE 1 $R3
    ${If} $R4 == "\"
      StrCpy $R6 $R3
    ${EndIf}
  ${Next}
  StrCpy $R9 $PROFILE $R6
  StrCpy $R0 0
  ${If} ${DIR} == $R7
  ${OrIf} ${DIR} == $R8
  ${OrIf} ${DIR} == $R9
    StrCpy $R0 1
  ${EndIf}
  ; 旧式 profile 别名根精确同拒（第一百三十九批 C，同 ISS 两
  ; 危险根判定、zip PS1 两 Assert 精确根集）：138C 拒 profiles
  ; 根/Public/ProgramData 本身、124C/125C 拒 profile/文档/
  ; 桌面/APPDATA/LOCALAPPDATA 本身，但 Windows 兼容 junction
  ; 别名三面零覆盖——profiles 根下 Default 是模板 profile
  ; （账号库与 Key 落模板会被每个新建用户继承）、Default User
  ; 是其 junction 别名、$PROFILE 下 Application Data/Local
  ; Settings（含其 Application Data）/My Documents 即
  ; APPDATA/LOCALAPPDATA/文档，系统盘 Documents and Settings
  ; 即 profiles 根、其下 profile 叶名即 $PROFILE 本身。别名根
  ; 选作程序/数据/备份目录装进别名指向的共享/用户树，登记
  ; /marker 指别名根时卸载照常询问并 RMDir /r 整棵别名树。
  ; 精确相等即拒（MSG 非空弹框中止、为空不问保留）；专用
  ; 子目录（Application Data\JarvisData 等）照常放行。
  ${If} ${DIR} == "$R9\Default"
  ${OrIf} ${DIR} == "$R9\Default User"
  ${OrIf} ${DIR} == "$PROFILE\Application Data"
  ${OrIf} ${DIR} == "$PROFILE\Local Settings"
  ${OrIf} ${DIR} == "$PROFILE\Local Settings\Application Data"
  ${OrIf} ${DIR} == "$PROFILE\My Documents"
    StrCpy $R0 1
  ${EndIf}
  ; 用户内容根精确同拒（第一百四十批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：124C/125C 拒 profile/文档/
  ; 桌面/APPDATA/LOCALAPPDATA 本身、138C 拒共享根、139C 拒
  ; 旧式别名根，但同类用户内容已知文件夹 $PROFILE 下
  ; Downloads/Pictures/Music/Videos 本身三面零覆盖——选作
  ; 程序/数据/备份目录，文件散落下载与媒体整树、账号库与
  ; Key 混进用户内容，登记/marker 指内容根时卸载照常询问
  ; 并 RMDir /r 整棵内容树连带删全部下载与媒体。精确相等
  ; 即拒（MSG 非空弹框中止、为空不问保留）；专用子目录
  ; （Downloads\JarvisData 等）照常放行。
  ${If} ${DIR} == "$PROFILE\Downloads"
  ${OrIf} ${DIR} == "$PROFILE\Pictures"
  ${OrIf} ${DIR} == "$PROFILE\Music"
  ${OrIf} ${DIR} == "$PROFILE\Videos"
    StrCpy $R0 1
  ${EndIf}
  ; AppData 容器根精确同拒（第一百四十一批 C，同 ISS 两危险根
  ; 判定、zip PS1 两 Assert 精确根集）：124C/125C 拒 APPDATA
  ; （Roaming）/LOCALAPPDATA（Local）本身、138C 拒共享根、139C
  ; 拒旧式别名根、140C 拒用户内容根，但二者父容器 $PROFILE 下
  ; AppData 与其下 LocalLow 三面零覆盖——选作程序/数据/备份
  ; 目录，文件散落全部应用数据容器、账号库与 Key 混进各应用
  ; 设置树，登记/marker 指容器根时卸载照常询问并 RMDir /r 整
  ; 棵 AppData 连带删全部应用数据。精确相等即拒（MSG 非空弹
  ; 框中止、为空不问保留）；专用子目录（AppData\JarvisData
  ; 等）照常放行。
  ${If} ${DIR} == "$PROFILE\AppData"
  ${OrIf} ${DIR} == "$PROFILE\AppData\LocalLow"
    StrCpy $R0 1
  ${EndIf}
  ; OneDrive 同步根精确同拒（第一百四十二批 C，同 ISS 两危险根
  ; 判定、zip PS1 两 Assert 精确根集）：141C 拒 AppData 容器根、
  ; 140C 拒用户内容根，但 OneDrive 同步根（OneDrive/
  ; OneDriveConsumer/OneDriveCommercial 环境根与 $PROFILE 下
  ; OneDrive）三面零覆盖——选作程序/数据/备份目录，文件散落
  ; 同步根、账号库与 Key 同步上云，登记/marker 指同步根时卸载
  ; 照常询问并 RMDir /r 整棵同步树且删除经同步传播到云端与
  ; 其余设备。环境根缺失 ReadEnvStr 为空串不误拒。精确相等即
  ; 拒（MSG 非空弹框中止、为空不问保留）；专用子目录
  ; （OneDrive\JarvisData 等）照常放行。
  ReadEnvStr $R3 "OneDrive"
  ReadEnvStr $R4 "OneDriveConsumer"
  ${If} ${DIR} == $R3
  ${OrIf} ${DIR} == $R4
  ${OrIf} ${DIR} == "$PROFILE\OneDrive"
    StrCpy $R0 1
  ${EndIf}
  ReadEnvStr $R3 "OneDriveCommercial"
  ${If} ${DIR} == $R3
    StrCpy $R0 1
  ${EndIf}
  ; 系统盘盘符取 $WINDIR 前两字符，profile 叶名取 $PROFILE
  ; 最后一个反斜杠之后（$R6 为该反斜杠下标）。
  StrCpy $R1 $WINDIR 2
  ${If} ${DIR} == "$R1\Documents and Settings"
    StrCpy $R0 1
  ${EndIf}
  StrLen $R2 $PROFILE
  IntOp $R6 $R6 + 1
  IntOp $R2 $R2 - $R6
  StrCpy $R5 $PROFILE $R2 $R6
  ${If} $R5 != ""
  ${AndIf} ${DIR} == "$R1\Documents and Settings\$R5"
    StrCpy $R0 1
  ${EndIf}
  ; 开始菜单/启动 shell 根与 All Users 别名根精确同拒（第一百四十三批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：138C 拒
  ; ProgramData 本身、139C 拒旧式 junction 别名、142C 拒 OneDrive
  ; 同步根，但 profiles 根下 All Users（junction 即 ProgramData
  ; 本身）与 Documents and Settings\All Users 别名拼写、用户/全用户
  ; Start Menu/Programs/Startup 已知文件夹根本身三面零覆盖——选作
  ; 程序/数据/备份目录文件散落开始菜单整树、Startup 下可执行件每次
  ; 登录自动运行、账号库与 Key 混进 shell 树，登记/marker 指 shell
  ; 根时卸载照常询问并 RMDir /r 整棵开始菜单连带全部快捷方式与
  ; 启动项。精确相等即拒（MSG 非空弹框中止、为空不问保留）；专用
  ; 子目录（Programs\Jarvis、All Users\JarvisData 等）照常放行。
  ; 环境根缺失 ReadEnvStr 为空串不误拒。
  ReadEnvStr $R3 "APPDATA"
  ${If} ${DIR} == "$R9\All Users"
  ${OrIf} ${DIR} == "$R1\Documents and Settings\All Users"
  ${OrIf} ${DIR} == "$R3\Microsoft\Windows\Start Menu"
  ${OrIf} ${DIR} == "$R3\Microsoft\Windows\Start Menu\Programs"
  ${OrIf} ${DIR} == "$R3\Microsoft\Windows\Start Menu\Programs\Startup"
  ${OrIf} ${DIR} == "$R7\Microsoft\Windows\Start Menu"
  ${OrIf} ${DIR} == "$R7\Microsoft\Windows\Start Menu\Programs"
  ${OrIf} ${DIR} == "$R7\Microsoft\Windows\Start Menu\Programs\Startup"
    StrCpy $R0 1
  ${EndIf}
  ; Public/全用户内容根精确同拒（第一百四十四批 C，同 ISS 两危险
  ; 根判定、zip PS1 两 Assert 精确根集）：138C 拒 %PUBLIC% 本身
  ; （$R8）、140C 拒用户内容根、143C 拒 common Start Menu，但
  ; %PUBLIC% 下 Desktop（全用户桌面）/Documents/Downloads/
  ; Pictures/Music/Videos 已知文件夹根本身三面零覆盖——选作程序
  ; /数据/备份目录，文件散落全用户共享内容树、账号库与 Key 对
  ; 本机所有用户可读可写，登记/marker 指公共内容根时卸载照常
  ; 询问并 RMDir /r 连带删全用户桌面与共享媒体。精确相等即拒
  ; （MSG 非空弹框中止、为空不问保留）；专用子目录
  ; （Public\Documents\JarvisData 等）照常放行。PUBLIC 缺失
  ; 时 $R8 为空串、子根为 \Desktop 等不误拒绝对路径。
  ${If} ${DIR} == "$R8\Desktop"
  ${OrIf} ${DIR} == "$R8\Documents"
  ${OrIf} ${DIR} == "$R8\Downloads"
  ${OrIf} ${DIR} == "$R8\Pictures"
  ${OrIf} ${DIR} == "$R8\Music"
  ${OrIf} ${DIR} == "$R8\Videos"
    StrCpy $R0 1
  ${EndIf}
  ; 用户已知文件夹剩余根精确同拒（第一百四十五批 C，同 ISS 两危险
  ; 根判定、zip PS1 两 Assert 精确根集）：124C/125C 拒 profile/
  ; Documents/Desktop/AppData 根、140C 拒 Downloads/Pictures/
  ; Music/Videos、144C 拒 Public 六子根，但 $PROFILE 下 Contacts/
  ; Favorites/Links/Saved Games/Searches/3D Objects 已知文件夹
  ; 剩余根本身三面零覆盖——选作程序/数据/备份目录，文件散落
  ; 联系人/收藏夹/存档整树、账号库与 Key 混进用户内容，登记/
  ; marker 指剩余根时卸载照常询问并 RMDir /r 连带删全部联系人、
  ; 收藏夹与游戏存档。精确相等即拒（MSG 非空弹框中止、为空不问
  ; 保留）；专用子目录（Favorites\JarvisData 等）照常放行。
  ${If} ${DIR} == "$PROFILE\Contacts"
  ${OrIf} ${DIR} == "$PROFILE\Favorites"
  ${OrIf} ${DIR} == "$PROFILE\Links"
  ${OrIf} ${DIR} == "$PROFILE\Saved Games"
  ${OrIf} ${DIR} == "$PROFILE\Searches"
  ${OrIf} ${DIR} == "$PROFILE\3D Objects"
    StrCpy $R0 1
  ${EndIf}
  ; shell状态根精确同拒（第一百四十六批 C，同 ISS 两危险根
  ; 判定、zip PS1 两 Assert 精确根集）：143C 拒开始菜单/启动
  ; shell 根、145C 拒已知文件夹剩余根，但漫游 shell 状态已知
  ; 文件夹根 $R3=APPDATA 下 Microsoft\Windows\SendTo/Recent/
  ; Templates/Network Shortcuts/Printer Shortcuts、Microsoft\
  ; Internet Explorer\Quick Launch 与全用户 $R7=ProgramData\
  ; Microsoft\Windows\Templates 本身三面零覆盖——选作程序/
  ; 数据/备份目录，文件散落发送到/最近文档/模板/网络与打印机
  ; 快捷方式/快速启动整树、账号库与 Key 混进漫游 shell 状态，
  ; 登记/marker 指状态根时卸载照常询问并 RMDir /r 连带删全部
  ; 最近文档快捷方式、模板、发送到目标与任务栏固定项。精确
  ; 相等即拒（MSG 非空弹框中止、为空不问保留）；专用子目录
  ; （SendTo\JarvisData 等）照常放行。APPDATA/ProgramData
  ; 缺失时 $R3/$R7 为空串、子根不误拒绝对路径。
  ${If} ${DIR} == "$R3\Microsoft\Windows\SendTo"
  ${OrIf} ${DIR} == "$R3\Microsoft\Windows\Recent"
  ${OrIf} ${DIR} == "$R3\Microsoft\Windows\Templates"
  ${OrIf} ${DIR} == "$R3\Microsoft\Windows\Network Shortcuts"
  ${OrIf} ${DIR} == "$R3\Microsoft\Windows\Printer Shortcuts"
  ${OrIf} ${DIR} == "$R3\Microsoft\Internet Explorer\Quick Launch"
  ${OrIf} ${DIR} == "$R7\Microsoft\Windows\Templates"
    StrCpy $R0 1
  ${EndIf}
  ; 本地shell缓存根精确同拒（第一百四十七批 C，同 ISS 两危险根
  ; 判定、zip PS1 两 Assert 精确根集）：146C 拒漫游 shell 状态
  ; 根、143C 拒开始菜单根，但本地 shell/浏览器缓存已知文件夹根
  ; $R4=LOCALAPPDATA 下 Microsoft\Windows\INetCache/
  ; INetCookies/History/WebCache/Explorer/Temporary Internet
  ; Files 与漫游 $R3=APPDATA\Microsoft\Windows\Cookies 本身
  ; 三面零覆盖——选作程序/数据/备份目录，文件散落浏览器缓存/
  ; 历史/cookies/缩略图缓存整树、账号库与 Key 落在磁盘清理与
  ; 缓存清除例行清空的树里，登记/marker 指缓存根时卸载照常
  ; 询问并 RMDir /r 连带删全部浏览历史、cookies 与缓存。精确
  ; 相等即拒（MSG 非空弹框中止、为空不问保留）；专用子目录
  ; （INetCache\JarvisData 等）照常放行。LOCALAPPDATA/APPDATA
  ; 缺失时 $R4/$R3 为空串、子根不误拒绝对路径。
  ReadEnvStr $R4 "LOCALAPPDATA"
  ${If} ${DIR} == "$R4\Microsoft\Windows\INetCache"
  ${OrIf} ${DIR} == "$R4\Microsoft\Windows\INetCookies"
  ${OrIf} ${DIR} == "$R4\Microsoft\Windows\History"
  ${OrIf} ${DIR} == "$R4\Microsoft\Windows\WebCache"
  ${OrIf} ${DIR} == "$R4\Microsoft\Windows\Explorer"
  ${OrIf} ${DIR} == "$R4\Microsoft\Windows\Temporary Internet Files"
  ${OrIf} ${DIR} == "$R3\Microsoft\Windows\Cookies"
    StrCpy $R0 1
  ${EndIf}
  ; 盘根系统托管根精确同拒（第一百四十八批 C，同 ISS 两危险根
  ; 判定、zip PS1 两 Assert 精确根集）：147C 拒本地 shell 缓存
  ; 根、138C 至 146C 拒共享/别名/内容/容器/同步/shell 根，但
  ; 盘根系统托管根三面零覆盖——任意盘直子的 $Recycle.Bin/
  ; System Volume Information/Config.Msi/MSOCache 与系统盘
  ; （$R1）直子的 PerfLogs/Recovery/Boot/EFI 本身可选作程序/
  ; 数据/备份目录：账号库与 Key 落进回收站/还原点/MSI 缓存/
  ; 恢复与引导树，清空回收站、磁盘清理与系统还原例行处置，
  ; 登记/marker 指之时卸载照常询问并 RMDir /r 整棵托管树。
  ; 精确相等即拒（MSG 非空弹框中止、为空不问保留）；专用子
  ; 目录（$Recycle.Bin\JarvisData 等）与非系统盘同名普通目录
  ; （D:\Recovery、D:\Boot）照常放行。任意盘判定只认盘符加
  ; 反斜杠加叶名精确相等，叶名含反斜杠即子目录不误拒。
  StrCpy $R5 ${DIR} 1 1
  StrCpy $R6 ${DIR} 1 2
  StrCpy $R2 ${DIR} "" 3
  ${If} $R5 == ":"
  ${AndIf} $R6 == "\"
    ${If} $R2 == "$Recycle.Bin"
    ${OrIf} $R2 == "System Volume Information"
    ${OrIf} $R2 == "Config.Msi"
    ${OrIf} $R2 == "MSOCache"
      StrCpy $R0 1
    ${EndIf}
  ${EndIf}
  ${If} ${DIR} == "$R1\PerfLogs"
  ${OrIf} ${DIR} == "$R1\Recovery"
  ${OrIf} ${DIR} == "$R1\Boot"
  ${OrIf} ${DIR} == "$R1\EFI"
    StrCpy $R0 1
  ${EndIf}
  ; 系统盘升级暂存根精确同拒（第一百四十九批 C，同 ISS 两危险
  ; 根判定、zip PS1 两 Assert 精确根集）：148C 拒盘根系统托管
  ; 根，但系统盘（$R1）直子的 Windows.old/$$WINDOWS.~BT/
  ; $$WINDOWS.~WS/$$WinREAgent/$$GetCurrent/$$SysReset/ESD/
  ; Windows10Upgrade 升级暂存与旧系统回滚根三面零覆盖——选作
  ; 程序/数据/备份目录，账号库与 Key 落进磁盘清理/存储感知/
  ; 升级完成例行整树删除的树（Windows.old 约十日后自动清），
  ; 登记/marker 指之时卸载照常询问并 RMDir /r 回滚与暂存整
  ; 树。精确相等即拒（MSG 非空弹框中止、为空不问保留，$$ 转
  ; 义字面 $ 防 makensis 读变量）；专用子目录
  ; （Windows.old\JarvisData 等）与非系统盘同名普通目录
  ; （D:\Windows.old、D:\ESD）照常放行。
  ${If} ${DIR} == "$R1\Windows.old"
  ${OrIf} ${DIR} == "$R1\$$WINDOWS.~BT"
  ${OrIf} ${DIR} == "$R1\$$WINDOWS.~WS"
  ${OrIf} ${DIR} == "$R1\$$WinREAgent"
  ${OrIf} ${DIR} == "$R1\$$GetCurrent"
  ${OrIf} ${DIR} == "$R1\$$SysReset"
  ${OrIf} ${DIR} == "$R1\ESD"
  ${OrIf} ${DIR} == "$R1\Windows10Upgrade"
    StrCpy $R0 1
  ${EndIf}
  ; per-user应用容器根精确同拒（第一百五十批 C，同 ISS 两危险
  ; 根判定、zip PS1 两 Assert 精确根集）：147C 拒本地 shell
  ; 缓存根、124C/125C 拒 LOCALAPPDATA 本身，但其下（$R4）
  ; per-user 应用容器根 Programs（per-user 版 Program
  ; Files、默认回退程序目录的父目录）/Packages（MSIX/UWP
  ; per-user 包数据容器）/Microsoft\WindowsApps（应用执行
  ; 别名根）本身三面零覆盖——选作程序/数据/备份目录，文件散
  ; 落全部 per-user 应用与 Store 包数据整树，登记/marker 指
  ; 之时卸载照常询问并 RMDir /r 连带删全部 per-user 程序与
  ; 包数据。精确相等即拒（MSG 非空弹框中止、为空不问保留）；
  ; 专用子目录（Programs\Jarvis 默认回退、Packages\
  ; JarvisData 等）照常放行。LOCALAPPDATA 缺失时 $R4 为空
  ; 串、子根不误拒绝对路径。
  ${If} ${DIR} == "$R4\Programs"
  ${OrIf} ${DIR} == "$R4\Packages"
  ${OrIf} ${DIR} == "$R4\Microsoft\WindowsApps"
    StrCpy $R0 1
  ${EndIf}
  ; Microsoft厂商容器根精确同拒（第一百五十一批 C，同 ISS 两
  ; 危险根判定、zip PS1 两 Assert 精确根集）：历批拒厂商容器
  ; 下的 shell 根（开始菜单143C、shell状态146C、本地shell
  ; 缓存147C、WindowsApps150C）与 AppData/ProgramData 容器
  ; 本身，但 Microsoft厂商容器根 $R3=APPDATA\Microsoft
  ; （漫游）/$R4=LOCALAPPDATA\Microsoft（本地）/
  ; $R7=ProgramData\Microsoft（全用户）本身三面零覆盖——选
  ; 作程序/数据/备份目录，文件散落 Office/Teams/Edge/shell
  ; 状态等全部 Microsoft 应用数据整树，登记/marker 指之时
  ; 卸载照常询问并 RMDir /r 连带删全部。精确相等即拒（MSG
  ; 非空弹框中止、为空不问保留）；专用子目录
  ; （Microsoft\JarvisData）照常放行。环境根缺失时
  ; $R3/$R4/$R7 为空串、子根不误拒绝对路径。
  ${If} ${DIR} == "$R3\Microsoft"
  ${OrIf} ${DIR} == "$R4\Microsoft"
  ${OrIf} ${DIR} == "$R7\Microsoft"
    StrCpy $R0 1
  ${EndIf}
  ; Windows凭据密钥库根精确同拒（第一百五十二批 C，同 ISS 两
  ; 危险根判定、zip PS1 两 Assert 精确根集）：151C 拒
  ; Microsoft厂商容器根本身，但其下凭据密钥库根
  ; $R3=APPDATA\Microsoft\Credentials 与
  ; $R4=LOCALAPPDATA\Microsoft\Credentials（凭据管理器）、
  ; $R3\Microsoft\Protect（DPAPI 主密钥）、
  ; $R3\Microsoft\Crypto 与 $R7=ProgramData\Microsoft\Crypto
  ; （RSA/DSS 用户与机器密钥）、$R4\Microsoft\Vault 与
  ; $R7\Microsoft\Vault（Windows Vault）本身三面零覆盖
  ; ——选作程序/数据/备份目录，文件散落凭据/密钥库，登记
  ; /marker 指之时卸载照常询问并 RMDir /r 连带删全部保存
  ; 凭据、DPAPI 主密钥与机器密钥，加密数据再无恢复路径。
  ; 精确相等即拒（MSG 非空弹框中止、为空不问保留）；专用
  ; 子目录（Credentials\JarvisData）照常放行。环境根缺失
  ; 时 $R3/$R4/$R7 为空串、子根不误拒绝对路径。
  ${If} ${DIR} == "$R3\Microsoft\Credentials"
  ${OrIf} ${DIR} == "$R4\Microsoft\Credentials"
  ${OrIf} ${DIR} == "$R3\Microsoft\Protect"
  ${OrIf} ${DIR} == "$R3\Microsoft\Crypto"
  ${OrIf} ${DIR} == "$R4\Microsoft\Vault"
  ${OrIf} ${DIR} == "$R7\Microsoft\Vault"
  ${OrIf} ${DIR} == "$R7\Microsoft\Crypto"
    StrCpy $R0 1
  ${EndIf}
  ; 证书/CNG密钥库根精确同拒（第一百五十三批 C，同 ISS 两
  ; 危险根判定、zip PS1 两 Assert 精确根集）：152C 拒凭据
  ; 密钥库根七处，但证书库根
  ; $R3=APPDATA\Microsoft\SystemCertificates、
  ; $R4=LOCALAPPDATA\Microsoft\SystemCertificates、
  ; $R7=ProgramData\Microsoft\SystemCertificates 与 CNG
  ; 用户密钥根 $R4\Microsoft\Crypto（152C 只覆盖
  ; Roaming/ProgramData Crypto，漏 Local 变体）本身三面
  ; 零覆盖——选作程序/数据/备份目录，文件散落证书/CNG
  ; 密钥库，登记/marker 指之时卸载照常询问并 RMDir /r
  ; 连带删用户/机器证书与 CNG 私钥，签名/加密数据再无
  ; 恢复。精确相等即拒（MSG 非空弹框中止、为空不问
  ; 保留）；专用子目录（SystemCertificates\JarvisData）
  ; 照常放行。环境根缺失时 $R3/$R4/$R7 为空串、子根不
  ; 误拒绝对路径。
  ${If} ${DIR} == "$R3\Microsoft\SystemCertificates"
  ${OrIf} ${DIR} == "$R4\Microsoft\SystemCertificates"
  ${OrIf} ${DIR} == "$R7\Microsoft\SystemCertificates"
  ${OrIf} ${DIR} == "$R4\Microsoft\Crypto"
    StrCpy $R0 1
  ${EndIf}
  ; 安装包缓存根精确同拒（第一百五十四批 C，同 ISS 两
  ; 危险根判定、zip PS1 两 Assert 精确根集）：153C 拒
  ; 证书/CNG 密钥库根，但 Burn/WiX 安装包缓存根
  ; $R7=ProgramData\Package Cache（全用户）与
  ; $R4=LOCALAPPDATA\Package Cache（per-user）本身三面
  ; 零覆盖——选作程序/数据/备份目录，文件散落缓存整树，
  ; 登记/marker 指之时卸载照常询问并 RMDir /r 连带删
  ; 全部 Burn 应用修复/修改/卸载所需的缓存安装包，无关
  ; 应用修复卸载随之断裂。精确相等即拒（MSG 非空弹框
  ; 中止、为空不问保留）；专用子目录
  ; （Package Cache\JarvisData）照常放行。环境根缺失
  ; 时 $R4/$R7 为空串、子根不误拒绝对路径。
  ${If} ${DIR} == "$R7\Package Cache"
  ${OrIf} ${DIR} == "$R4\Package Cache"
    StrCpy $R0 1
  ${EndIf}
  ; 崩溃转储根精确同拒（第一百五十五批 C，同 ISS 两
  ; 危险根判定、zip PS1 两 Assert 精确根集）：154C 拒
  ; 安装包缓存根，但崩溃转储/错误报告根
  ; $R4=LOCALAPPDATA\CrashDumps（per-user 应用崩溃
  ; 转储）、$R4\Microsoft\Windows\WER（per-user 错误
  ; 报告）与 $R7=ProgramData\Microsoft\Windows\WER
  ; （全用户错误报告）本身三面零覆盖——选作程序/数据/
  ; 备份目录，文件散落进程内存转储与错误报告整树，磁盘
  ; 清理/WER 清理例行处置，登记/marker 指之时卸载照常
  ; 询问并 RMDir /r 连带删全部转储与报告。精确相等即拒
  ; （MSG 非空弹框中止、为空不问保留）；专用子目录
  ; （CrashDumps\JarvisData、WER\JarvisData）与普通
  ; 同名目录照常放行。环境根缺失时 $R4/$R7 为空串、
  ; 子根不误拒绝对路径。
  ${If} ${DIR} == "$R4\CrashDumps"
  ${OrIf} ${DIR} == "$R4\Microsoft\Windows\WER"
  ${OrIf} ${DIR} == "$R7\Microsoft\Windows\WER"
    StrCpy $R0 1
  ${EndIf}
  ; 身份令牌缓存根精确同拒（第一百五十六批 C，同 ISS 两
  ; 危险根判定、zip PS1 两 Assert 精确根集）：155C 拒
  ; 崩溃转储根、152C/153C 拒凭据/证书/CNG 密钥库根，
  ; 但身份令牌缓存根 $R4=LOCALAPPDATA\Microsoft\TokenBroker
  ; （WAM 令牌代理缓存）、$R4\Microsoft\IdentityCache
  ; （Azure AD 身份缓存）与 $R4\Microsoft\OneAuth
  ; （OneAuth 账号缓存）本身三面零覆盖——选作程序/数据/
  ; 备份目录，文件散落登录令牌缓存整树，登记/marker 指之
  ; 时卸载照常询问并 RMDir /r 连带删全部 Microsoft/工作
  ; 账号登录令牌与身份缓存，全应用被迫重新登录。精确
  ; 相等即拒（MSG 非空弹框中止、为空不问保留）；专用
  ; 子目录（TokenBroker\JarvisData、OneAuth\JarvisData）
  ; 与普通同名目录照常放行。环境根缺失时 $R4 为空串、
  ; 子根不误拒绝对路径。
  ${If} ${DIR} == "$R4\Microsoft\TokenBroker"
  ${OrIf} ${DIR} == "$R4\Microsoft\IdentityCache"
  ${OrIf} ${DIR} == "$R4\Microsoft\OneAuth"
    StrCpy $R0 1
  ${EndIf}
  ; 全用户系统服务数据根精确同拒（第一百五十七批 C，同 ISS
  ; 两危险根判定、zip PS1 两 Assert 精确根集）：$R7=ProgramData
  ; \Microsoft\Ngc（Hello PIN 容器）、\Microsoft\Windows
  ; Defender（定义/隔离区）与 \Microsoft\Search（搜索索引）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删 PIN 容器/隔离区/
  ; 索引。精确相等即拒；专用子目录照常放行。$R7 空串不误拒。
  ${If} ${DIR} == "$R7\Microsoft\Ngc"
  ${OrIf} ${DIR} == "$R7\Microsoft\Windows Defender"
  ${OrIf} ${DIR} == "$R7\Microsoft\Search"
    StrCpy $R0 1
  ${EndIf}
  ; Windows更新编排/下载队列根精确同拒（第一百五十八批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R7=ProgramData\USOShared（更新编排共享状态）、
  ; \USOPrivate（更新存储）与 \Microsoft\Network\Downloader
  ; （BITS 传输队列）本身三面零覆盖——卸载 RMDir /r 连带删
  ; 更新编排状态/已下载更新存储/BITS 队列，Windows 更新与
  ; 后台下载断裂。精确相等即拒；专用子目录照常放行。
  ; $R7 空串不误拒。
  ${If} ${DIR} == "$R7\USOShared"
  ${OrIf} ${DIR} == "$R7\USOPrivate"
  ${OrIf} ${DIR} == "$R7\Microsoft\Network\Downloader"
    StrCpy $R0 1
  ${EndIf}
  ; 网络连接配置文件根精确同拒（第一百五十九批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R7=ProgramData\Microsoft\Wlansvc（Wi-Fi 配置文件）、
  ; \Microsoft\WwanSvc（移动宽带配置文件）、\Microsoft\
  ; Network\Connections（全用户 RAS/VPN 电话簿）与
  ; $R3=APPDATA\Microsoft\Network\Connections（当前用户
  ; RAS/VPN 电话簿）本身三面零覆盖——卸载 RMDir /r 连带
  ; 删保存的 Wi-Fi/移动宽带配置文件与 RAS/VPN 电话簿，
  ; 网络连接断裂。精确相等即拒；专用子目录照常放行。
  ; $R7/$R3 空串不误拒。
  ${If} ${DIR} == "$R7\Microsoft\Wlansvc"
  ${OrIf} ${DIR} == "$R7\Microsoft\WwanSvc"
  ${OrIf} ${DIR} == "$R7\Microsoft\Network\Connections"
  ${OrIf} ${DIR} == "$R3\Microsoft\Network\Connections"
    StrCpy $R0 1
  ${EndIf}
  ; 系统状态数据库根精确同拒（第一百六十批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R7=ProgramData\Microsoft\Windows\AppRepository（应用
  ; 部署 StateRepository）、\Microsoft\Windows\
  ; CapabilityAccessManager（隐私能力授权同意数据库）、
  ; $R4=LOCALAPPDATA\Microsoft\Windows\CloudStore（shell/
  ; 设置 CloudStore）与 $R4\ConnectedDevicesPlatform（活动
  ; 历史/CDP 缓存）本身三面零覆盖——卸载 RMDir /r 连带删
  ; 应用部署状态、能力授权记录、shell 设置状态与活动
  ; 历史，Store/应用部署与隐私授权状态断裂。精确相等即
  ; 拒；专用子目录照常放行。$R7/$R4 空串不误拒。
  ${If} ${DIR} == "$R7\Microsoft\Windows\AppRepository"
  ${OrIf} ${DIR} == "$R7\Microsoft\Windows\CapabilityAccessManager"
  ${OrIf} ${DIR} == "$R4\Microsoft\Windows\CloudStore"
  ${OrIf} ${DIR} == "$R4\ConnectedDevicesPlatform"
    StrCpy $R0 1
  ${EndIf}
  ; 系统交付与安全状态根精确同拒（第一百六十一批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R7=ProgramData\Microsoft\Windows\DeliveryOptimization
  ; （传递优化更新缓存）、\Microsoft\Provisioning（配置
  ; 包）、\Microsoft\Diagnosis（诊断数据/DiagTrack ETL
  ; 日志）与 \Microsoft\Windows Security（Windows 安全
  ; 中心状态）本身三面零覆盖——卸载 RMDir /r 连带删更新
  ; 交付缓存、已应用配置包、诊断数据与安全中心状态，
  ; 更新交付、设备配置与安全状态断裂。精确相等即拒；
  ; 专用子目录照常放行。$R7 空串不误拒。
  ${If} ${DIR} == "$R7\Microsoft\Windows\DeliveryOptimization"
  ${OrIf} ${DIR} == "$R7\Microsoft\Provisioning"
  ${OrIf} ${DIR} == "$R7\Microsoft\Diagnosis"
  ${OrIf} ${DIR} == "$R7\Microsoft\Windows Security"
    StrCpy $R0 1
  ${EndIf}
  ; 系统策略与设备状态根精确同拒（第一百六十二批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R7=ProgramData\Microsoft\Group Policy（已应用组
  ; 策略缓存）、\Microsoft\Windows\Maps（离线地图）、
  ; \Microsoft\Windows\DeviceMetadataStore（设备元数据
  ; 包）与 \Microsoft\Windows\Hyper-V（Hyper-V 虚拟机
  ; 配置）本身三面零覆盖——卸载 RMDir /r 连带删已应用
  ; 策略、离线地图、设备元数据与虚拟机配置，策略应用、
  ; 地图、设备呈现与虚拟化断裂。精确相等即拒；专用
  ; 子目录照常放行。$R7 空串不误拒。
  ${If} ${DIR} == "$R7\Microsoft\Group Policy"
  ${OrIf} ${DIR} == "$R7\Microsoft\Windows\Maps"
  ${OrIf} ${DIR} == "$R7\Microsoft\Windows\DeviceMetadataStore"
  ${OrIf} ${DIR} == "$R7\Microsoft\Windows\Hyper-V"
    StrCpy $R0 1
  ${EndIf}
  ; 系统容器与外壳内容根精确同拒（第一百六十三批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R7=ProgramData\Microsoft\Windows\Containers（Windows
  ; 容器与 Sandbox 基础镜像/状态）、\Microsoft\Windows\
  ; GameExplorer（游戏资源管理器元数据/封面）、\Microsoft\
  ; Windows\Ringtones（系统铃声）与 \Microsoft\Windows\
  ; RetailDemo（零售演示内容/状态）本身三面零覆盖——卸载
  ; RMDir /r 连带删容器镜像/状态、游戏元数据、系统铃声与
  ; 零售演示内容，容器/Sandbox、游戏资源管理器、铃声与
  ; 零售演示状态断裂。精确相等即拒；专用子目录照常放行。
  ; $R7 空串不误拒。
  ${If} ${DIR} == "$R7\Microsoft\Windows\Containers"
  ${OrIf} ${DIR} == "$R7\Microsoft\Windows\GameExplorer"
  ${OrIf} ${DIR} == "$R7\Microsoft\Windows\Ringtones"
  ${OrIf} ${DIR} == "$R7\Microsoft\Windows\RetailDemo"
    StrCpy $R0 1
  ${EndIf}
  ; 每用户外壳状态根精确同拒（第一百六十四批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4=LOCALAPPDATA\Microsoft\Windows\Fonts（每用户
  ; 字体）、\Microsoft\Windows\Notifications（通知
  ; 数据库）、\Microsoft\Windows\Clipboard（剪贴板
  ; 历史）与 \Microsoft\Windows\Themes（每用户主题）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删每用户字体、
  ; 通知历史、剪贴板历史与主题，字体、通知、剪贴板与
  ; 主题状态断裂。精确相等即拒；专用子目录照常放行。
  ; $R4 空串不误拒。
  ${If} ${DIR} == "$R4\Microsoft\Windows\Fonts"
  ${OrIf} ${DIR} == "$R4\Microsoft\Windows\Notifications"
  ${OrIf} ${DIR} == "$R4\Microsoft\Windows\Clipboard"
  ${OrIf} ${DIR} == "$R4\Microsoft\Windows\Themes"
    StrCpy $R0 1
  ${EndIf}
  ; 每用户外壳库与账户同步根精确同拒（第一百六十五批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3=APPDATA\Microsoft\Windows\Libraries（库定义）、
  ; \Microsoft\Windows\AccountPictures（账户头像）、
  ; $R4=LOCALAPPDATA\Microsoft\Windows\SettingSync
  ; （设置同步状态）与 \Microsoft\Windows\Application
  ; Shortcuts（应用快捷方式）本身三面零覆盖——卸载
  ; RMDir /r 连带删库定义、账户头像、设置同步状态与
  ; 应用快捷方式，库、头像、同步与快捷方式状态断裂。
  ; 精确相等即拒；专用子目录照常放行。$R3/$R4 空串不误拒。
  ${If} ${DIR} == "$R3\Microsoft\Windows\Libraries"
  ${OrIf} ${DIR} == "$R3\Microsoft\Windows\AccountPictures"
  ${OrIf} ${DIR} == "$R4\Microsoft\Windows\SettingSync"
  ${OrIf} ${DIR} == "$R4\Microsoft\Windows\Application Shortcuts"
    StrCpy $R0 1
  ${EndIf}
  ; 浏览器配置文件根精确同拒（第一百六十六批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4=LOCALAPPDATA\Microsoft\Edge\User Data（Edge
  ; 全部配置文件）、\Google\Chrome\User Data（Chrome
  ; 全部配置文件）、$R3=APPDATA\Mozilla\Firefox\Profiles
  ; （Firefox 漫游配置文件）与 $R4\Mozilla\Firefox\
  ; Profiles（Firefox 本地缓存配置文件）本身三面零
  ; 覆盖——卸载 RMDir /r 连带删全部浏览器配置文件、
  ; 保存的密码、历史与会话，浏览器状态断裂。
  ; 精确相等即拒；专用子目录照常放行。$R3/$R4 空串不误拒。
  ${If} ${DIR} == "$R4\Microsoft\Edge\User Data"
  ${OrIf} ${DIR} == "$R4\Google\Chrome\User Data"
  ${OrIf} ${DIR} == "$R3\Mozilla\Firefox\Profiles"
  ${OrIf} ${DIR} == "$R4\Mozilla\Firefox\Profiles"
    StrCpy $R0 1
  ${EndIf}
  ; 邮件客户端配置文件根精确同拒（第一百六十七批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3=APPDATA\Microsoft\Outlook（Outlook 漫游配置
  ; 文件与签名/规则）、$R4=LOCALAPPDATA\Microsoft\
  ; Outlook（Outlook 本地 OST/PST 数据文件）、
  ; $R3\Thunderbird\Profiles（Thunderbird 漫游配置
  ; 文件）与 $R4\Thunderbird\Profiles（Thunderbird
  ; 本地缓存配置文件）本身三面零覆盖——卸载 RMDir /r
  ; 连带删全部邮件账户配置、本地邮件数据与地址簿，
  ; 邮件状态断裂。精确相等即拒；专用子目录照常放行。
  ; $R3/$R4 空串不误拒。
  ${If} ${DIR} == "$R3\Microsoft\Outlook"
  ${OrIf} ${DIR} == "$R4\Microsoft\Outlook"
  ${OrIf} ${DIR} == "$R3\Thunderbird\Profiles"
  ${OrIf} ${DIR} == "$R4\Thunderbird\Profiles"
    StrCpy $R0 1
  ${EndIf}
  ; 即时通讯/协作客户端配置文件根精确同拒（第一百六十八批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3=APPDATA\Microsoft\Teams（Teams 经典版漫游配置
  ; 文件与本地缓存）、$R3\Slack（Slack 工作区配置与
  ; 缓存）、$R3\discord（Discord 账户配置与缓存）与
  ; $R3\Zoom（Zoom 会议配置与录制设置）本身三面零覆盖
  ; ——卸载 RMDir /r 连带删全部协作账户配置、聊天缓存
  ; 与会议设置，协作状态断裂。精确相等即拒；专用子目录
  ; 照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\Microsoft\Teams"
  ${OrIf} ${DIR} == "$R3\Slack"
  ${OrIf} ${DIR} == "$R3\discord"
  ${OrIf} ${DIR} == "$R3\Zoom"
    StrCpy $R0 1
  ${EndIf}
  ; 开发工具/IDE 配置文件根精确同拒（第一百六十九批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Code（VS Code 用户设置、工作区存储与扩展状态）、
  ; $R3\Cursor（Cursor 编辑器配置文件与工作区状态）、
  ; $R3\JetBrains（JetBrains IDE 漫游配置）与
  ; $R4\JetBrains（JetBrains 本地缓存与索引）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删全部编辑器/IDE 配置
  ; 文件、工作区状态与索引，开发环境断裂。精确相等即拒；
  ; 专用子目录照常放行。$R3/$R4 空串不误拒。
  ${If} ${DIR} == "$R3\Code"
  ${OrIf} ${DIR} == "$R3\Cursor"
  ${OrIf} ${DIR} == "$R3\JetBrains"
  ${OrIf} ${DIR} == "$R4\JetBrains"
    StrCpy $R0 1
  ${EndIf}
  ; 密码管理器保险库根精确同拒（第一百七十批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\1Password（1Password 本地保险库数据库）、
  ; $R3\1Password（1Password 应用设置）、
  ; $R3\Bitwarden（Bitwarden data.json 保险库）与
  ; $R3\KeePassXC（KeePassXC 配置与最近数据库/密钥
  ; 文件引用）本身三面零覆盖——卸载 RMDir /r 连带删
  ; 本地保险库与解锁配置，凭据再无恢复。精确相等即拒；
  ; 专用子目录照常放行。$R3/$R4 空串不误拒。
  ${If} ${DIR} == "$R4\1Password"
  ${OrIf} ${DIR} == "$R3\1Password"
  ${OrIf} ${DIR} == "$R3\Bitwarden"
  ${OrIf} ${DIR} == "$R3\KeePassXC"
    StrCpy $R0 1
  ${EndIf}
  ; 开发凭证根精确同拒（第一百七十一批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $PROFILE\.ssh（OpenSSH 私钥/config/known_hosts）、
  ; $R3\gnupg（GnuPG/Gpg4win 私钥与信任库）、
  ; $PROFILE\.aws（AWS config/credentials）与
  ; $PROFILE\.kube（kubeconfig 集群凭证/token）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删 SSH/GPG 私钥与
  ; 云/集群凭证，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$PROFILE\.ssh"
  ${OrIf} ${DIR} == "$R3\gnupg"
  ${OrIf} ${DIR} == "$PROFILE\.aws"
  ${OrIf} ${DIR} == "$PROFILE\.kube"
    StrCpy $R0 1
  ${EndIf}
  ; 云/容器凭证根精确同拒（第一百七十二批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $PROFILE\.azure（Azure CLI 账户配置/MSAL token
  ; 缓存/服务主体条目）、$R3\gcloud（Google Cloud
  ; CLI 配置/凭据/ADC）、$PROFILE\.docker（Docker
  ; config.json 镜像仓库认证与凭据助手设置）与
  ; $R3\terraform.d（Terraform credentials.tfrc.json
  ; HCP/Terraform Enterprise token 与插件）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删云/仓库/基础设施
  ; token，再无恢复。精确相等即拒；专用子目录照常
  ; 放行。$R3 空串不误拒。
  ${If} ${DIR} == "$PROFILE\.azure"
  ${OrIf} ${DIR} == "$R3\gcloud"
  ${OrIf} ${DIR} == "$PROFILE\.docker"
  ${OrIf} ${DIR} == "$R3\terraform.d"
    StrCpy $R0 1
  ${EndIf}
  ; 包注册表凭证根精确同拒（第一百七十三批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\GitHub CLI（gh hosts.yml/config.yml 账户与
  ; token 条目）、$PROFILE\.cargo（Cargo
  ; credentials.toml 注册表 token 与 bin）、
  ; $PROFILE\.m2（Maven settings.xml 服务器凭证/
  ; settings-security.xml 主密码/本地仓库）与
  ; $R3\NuGet（NuGet.Config 包源凭证）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删注册表/GitHub
  ; token，再无恢复。精确相等即拒；专用子目录照常
  ; 放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\GitHub CLI"
  ${OrIf} ${DIR} == "$PROFILE\.cargo"
  ${OrIf} ${DIR} == "$PROFILE\.m2"
  ${OrIf} ${DIR} == "$R3\NuGet"
    StrCpy $R0 1
  ${EndIf}
  ; 开发工具链家目录根精确同拒（第一百七十四批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $PROFILE\.gradle（Gradle gradle.properties 凭证/
  ; 签名属性、wrapper 发行版、缓存与 daemon）、
  ; $PROFILE\.nuget（NuGet 全局包文件夹 packages/
  ; http-cache，与 $R3\NuGet 配置根不同）、
  ; $PROFILE\.rustup（rustup 工具链与 settings.toml，
  ; 与 .cargo 不同）与 $PROFILE\.android（adbkey
  ; 私钥、debug.keystore 与 AVD）本身三面零覆盖——
  ; 卸载 RMDir /r 连带删工具链、签名/adb 密钥与凭证
  ; 属性，再无恢复。精确相等即拒；专用子目录照常
  ; 放行。
  ${If} ${DIR} == "$PROFILE\.gradle"
  ${OrIf} ${DIR} == "$PROFILE\.nuget"
  ${OrIf} ${DIR} == "$PROFILE\.rustup"
  ${OrIf} ${DIR} == "$PROFILE\.android"
    StrCpy $R0 1
  ${EndIf}
  ; 运行时版本管理根精确同拒（第一百七十五批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $PROFILE\.bun（Bun bin 与 install/cache 全局包）、
  ; $R4\Volta（$R4=LOCALAPPDATA，Volta Windows
  ; 家目录：tools/image 的 Node/npm/yarn 工具链、
  ; bin shims 与用户默认工具链，与 Unix 的 .volta
  ; 不同）、$PROFILE\.pyenv（pyenv-win 的
  ; pyenv-win/versions Python 安装与 bin/shims）与
  ; $PROFILE\.dotnet（tools 全局工具与用户级 .NET
  ; 状态）本身三面零覆盖——卸载 RMDir /r 连带删
  ; 运行时、shims 与全局工具，再无恢复。精确相等
  ; 即拒；专用子目录照常放行。$R4 空串不误拒。
  ${If} ${DIR} == "$PROFILE\.bun"
  ${OrIf} ${DIR} == "$R4\Volta"
  ${OrIf} ${DIR} == "$PROFILE\.pyenv"
  ${OrIf} ${DIR} == "$PROFILE\.dotnet"
    StrCpy $R0 1
  ${EndIf}
  ; 包管理器全局家目录根精确同拒（第一百七十六批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Composer（$R3=APPDATA，Composer Windows
  ; 家目录：auth.json 仓库凭证、全局 config 与
  ; vendor/bin）、$R3\npm（npm Windows 全局
  ; prefix：node_modules 全局包与命令 shims）、
  ; $R4\pnpm（$R4=LOCALAPPDATA，PNPM_HOME：
  ; pnpm 本体、全局包、shims 与 store）与
  ; $PROFILE\.gem（RubyGems credentials API key
  ; 与用户 gems）本身三面零覆盖——卸载 RMDir /r
  ; 连带删全局包、shims 与注册表凭证，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; $R3/$R4 空串不误拒。
  ${If} ${DIR} == "$R3\Composer"
  ${OrIf} ${DIR} == "$R3\npm"
  ${OrIf} ${DIR} == "$R4\pnpm"
  ${OrIf} ${DIR} == "$PROFILE\.gem"
    StrCpy $R0 1
  ${EndIf}
  ; AI助手与本地模型家目录根精确同拒（第一百七十七批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $PROFILE\.claude（Claude Code 家目录：settings、
  ; 会话历史、skills/plugins 与登录状态）、
  ; $PROFILE\.codex（Codex 家目录：config.toml、
  ; auth.json 凭证、history 与 logs）、
  ; $PROFILE\.cursor（Cursor 用户家目录：扩展与
  ; MCP 配置）与 $PROFILE\.ollama（Ollama 家目录：
  ; 已下载本地模型 blobs 与 manifests）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删登录状态、会话
  ; 历史、扩展与数 GB 已下载模型，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\.claude"
  ${OrIf} ${DIR} == "$PROFILE\.codex"
  ${OrIf} ${DIR} == "$PROFILE\.cursor"
  ${OrIf} ${DIR} == "$PROFILE\.ollama"
    StrCpy $R0 1
  ${EndIf}
  ; 编辑器扩展家目录根精确同拒（第一百七十八批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $PROFILE\.vscode（VS Code 用户家目录：已装扩展）、
  ; $PROFILE\.windsurf（Windsurf 用户家目录：扩展）、
  ; $PROFILE\.trae（Trae 用户家目录：扩展）与
  ; $PROFILE\.eclipse（Eclipse 用户家目录：p2 pool
  ; 与 plugins）本身三面零覆盖——卸载 RMDir /r
  ; 连带删全部已装扩展与插件，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\.vscode"
  ${OrIf} ${DIR} == "$PROFILE\.windsurf"
  ${OrIf} ${DIR} == "$PROFILE\.trae"
  ${OrIf} ${DIR} == "$PROFILE\.eclipse"
    StrCpy $R0 1
  ${EndIf}
  ; 跨平台工具家目录根精确同拒（第一百七十九批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $PROFILE\.config（多款跨平台 CLI/终端工具的
  ; 配置根）、$PROFILE\.local（本地数据/状态/bin
  ; 根）、$PROFILE\.cache（跨平台工具缓存根）与
  ; $PROFILE\.deno（Deno 家目录：bin 与模块缓存）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删全部跨平台
  ; 工具配置、本地数据、缓存与 Deno 运行时/模块
  ; 缓存，再无恢复。精确相等即拒；专用子目录放行。
  ${If} ${DIR} == "$PROFILE\.config"
  ${OrIf} ${DIR} == "$PROFILE\.local"
  ${OrIf} ${DIR} == "$PROFILE\.cache"
  ${OrIf} ${DIR} == "$PROFILE\.deno"
    StrCpy $R0 1
  ${EndIf}
  ; 基础设施工具家目录根精确同拒（第一百八十批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $PROFILE\.minikube（本地 Kubernetes 集群/证书/
  ; 配置）、$PROFILE\.vagrant.d（Vagrant boxes/密钥/
  ; 机器状态）、$PROFILE\.ansible（Ansible roles/
  ; collections/配置）与 $PROFILE\.terraform.d
  ; （Terraform 插件缓存与凭证文件）本身三面零覆盖
  ; ——卸载 RMDir /r 连带删本地集群、虚拟机镜像与
  ; 状态、自动化资产、插件缓存与凭证，再无恢复。
  ; 精确相等即拒；专用子目录放行。
  ${If} ${DIR} == "$PROFILE\.minikube"
  ${OrIf} ${DIR} == "$PROFILE\.vagrant.d"
  ${OrIf} ${DIR} == "$PROFILE\.ansible"
  ${OrIf} ${DIR} == "$PROFILE\.terraform.d"
    StrCpy $R0 1
  ${EndIf}
  ; 部署平台工具家目录根精确同拒（第一百八十一批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $PROFILE\.pulumi（Pulumi 凭证/stack 状态/插件）、
  ; $PROFILE\.fly（Fly.io CLI 配置与登录态）、
  ; $PROFILE\.wrangler（Cloudflare Wrangler 配置/
  ; 登录态/缓存）与 $PROFILE\.supabase（Supabase CLI
  ; 配置与访问令牌）本身三面零覆盖——卸载 RMDir /r
  ; 连带删部署凭证、stack 状态、平台配置与缓存，
  ; 再无恢复。精确相等即拒；专用子目录放行。
  ${If} ${DIR} == "$PROFILE\.pulumi"
  ${OrIf} ${DIR} == "$PROFILE\.fly"
  ${OrIf} ${DIR} == "$PROFILE\.wrangler"
  ${OrIf} ${DIR} == "$PROFILE\.supabase"
    StrCpy $R0 1
  ${EndIf}
  ; 云厂商 CLI 凭证根精确同拒（第一百八十二批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $PROFILE\.oci（Oracle Cloud CLI 配置与 API 签名
  ; 私钥）、$PROFILE\.aliyun（Alibaba Cloud CLI
  ; config.json AccessKey）、$PROFILE\.tccli
  ; （Tencent Cloud CLI default.credential
  ; SecretId/SecretKey）与 $PROFILE\.hcloud（Huawei
  ; Cloud KooCLI config.json 加密 AK/SK）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删云厂商凭证与 CLI
  ; 配置，再无恢复。精确相等即拒；专用子目录放行。
  ${If} ${DIR} == "$PROFILE\.oci"
  ${OrIf} ${DIR} == "$PROFILE\.aliyun"
  ${OrIf} ${DIR} == "$PROFILE\.tccli"
  ${OrIf} ${DIR} == "$PROFILE\.hcloud"
    StrCpy $R0 1
  ${EndIf}
  ; AI 编程助手家目录根精确同拒（第一百八十三批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $PROFILE\.gemini（Gemini CLI settings.json、
  ; oauth_creds.json 与 .env API Key）、
  ; $PROFILE\.continue（Continue config.yaml 与
  ; .env secrets）、$PROFILE\.codeium（Codeium /
  ; Windsurf windsurf\mcp_config.json 与登录状态）与
  ; $PROFILE\.augment（Augment Auggie CLI
  ; settings.json 与 session.json 登录会话）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删 AI 助手凭证与
  ; 配置，再无恢复。精确相等即拒；专用子目录放行。
  ${If} ${DIR} == "$PROFILE\.gemini"
  ${OrIf} ${DIR} == "$PROFILE\.continue"
  ${OrIf} ${DIR} == "$PROFILE\.codeium"
  ${OrIf} ${DIR} == "$PROFILE\.augment"
    StrCpy $R0 1
  ${EndIf}
  ; 同步与远程接入配置根精确同拒（第一百八十四批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $PROFILE\OpenVPN（OpenVPN GUI 每用户
  ; config\*.ovpn 与证书/密钥）、$R4\Syncthing
  ; （config.xml 与 cert.pem/key.pem 设备身份）、
  ; $R3\rclone（rclone.conf 云存储令牌/密码）与
  ; $R3\kopia（repository.config 备份仓库连接配置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删 VPN、同步、
  ; 云存储与备份凭证与配置，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。$R3/$R4 空串不误拒。
  ${If} ${DIR} == "$PROFILE\OpenVPN"
  ${OrIf} ${DIR} == "$R4\Syncthing"
  ${OrIf} ${DIR} == "$R3\rclone"
  ${OrIf} ${DIR} == "$R3\kopia"
    StrCpy $R0 1
  ${EndIf}
  ; 笔记与学习数据根精确同拒（第一百八十五批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\obsidian（Obsidian 全局设置与 vault 清单
  ; obsidian.json）、$PROFILE\.config\joplin-desktop
  ; （Joplin profile，database.sqlite 全部笔记与
  ; resources 附件）、$PROFILE\.logseq（Logseq 插件
  ; 与设置）与 $R3\Anki2（Anki collection 牌组、
  ; 媒体与备份）本身三面零覆盖——卸载 RMDir /r 连带删
  ; 笔记、学习牌组与应用配置，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\obsidian"
  ${OrIf} ${DIR} == "$PROFILE\.config\joplin-desktop"
  ${OrIf} ${DIR} == "$PROFILE\.logseq"
  ${OrIf} ${DIR} == "$R3\Anki2"
    StrCpy $R0 1
  ${EndIf}
  ; 设计与创作工具数据根精确同拒（第一百八十六批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\GIMP（GIMP 各版本配置、笔刷、脚本与插件）、
  ; $R3\inkscape（Inkscape 偏好、扩展与模板）、
  ; $R3\krita（Krita 资源库：笔刷、预设与
  ; resourcecache.sqlite）与 $R3\Blender Foundation
  ; （Blender 各版本配置、脚本、预设与 startup/
  ; userpref blend 文件）本身三面零覆盖——卸载
  ; RMDir /r 连带删创作工具配置、笔刷、预设与扩展，
  ; 再无恢复。精确相等即拒；专用子目录照常放行。
  ; $R3 空串不误拒。
  ${If} ${DIR} == "$R3\GIMP"
  ${OrIf} ${DIR} == "$R3\inkscape"
  ${OrIf} ${DIR} == "$R3\krita"
  ${OrIf} ${DIR} == "$R3\Blender Foundation"
    StrCpy $R0 1
  ${EndIf}
  ; 音视频工具数据根精确同拒（第一百八十七批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\audacity（Audacity audacity.cfg、
  ; pluginregistry/pluginsettings 与 Plug-Ins）、
  ; $R3\obs-studio（OBS Studio 配置档、场景集合、
  ; plugin_config 与日志）、$R3\HandBrake
  ; （HandBrake 配置数据与自定义预设）与 $R3\vlc
  ; （VLC vlcrc 偏好、热键与 vlc-qt-interface.ini）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删音视频
  ; 工具配置、配置档、场景、预设与插件，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; $R3 空串不误拒。
  ${If} ${DIR} == "$R3\audacity"
  ${OrIf} ${DIR} == "$R3\obs-studio"
  ${OrIf} ${DIR} == "$R3\HandBrake"
  ${OrIf} ${DIR} == "$R3\vlc"
    StrCpy $R0 1
  ${EndIf}
  ; 文档与阅读工具数据根精确同拒（第一百八十八批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\LibreOffice（LibreOffice 4\user 配置档：扩展、
  ; 自定义词典与模板）、$R3\Adobe（Adobe 各产品偏好与
  ; Acrobat DC 自定义图章）、$R4\SumatraPDF
  ; （SumatraPDF-settings.txt 设置与缩略图缓存，亦为
  ; 每用户默认安装目录）与 $R3\Zotero
  ; （Zotero\Profiles 配置档偏好与扩展）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删文档与阅读工具
  ; 配置档、偏好、图章与扩展，再无恢复。精确相等
  ; 即拒；专用子目录照常放行。$R3/$R4 空串不误拒。
  ${If} ${DIR} == "$R3\LibreOffice"
  ${OrIf} ${DIR} == "$R3\Adobe"
  ${OrIf} ${DIR} == "$R4\SumatraPDF"
  ${OrIf} ${DIR} == "$R3\Zotero"
    StrCpy $R0 1
  ${EndIf}
  ; 笔记与写作工具数据根精确同拒（第一百八十九批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Notion（Notion 桌面版会话、离线缓存与偏好）、
  ; $R3\Evernote（Evernote 本地笔记数据库）、
  ; $R3\Typora（Typora settings.toml 设置、themes
  ; 主题、templates 模板与 snippets）与 $R3\calibre
  ; （calibre 配置目录：customize.py.json、gui.json
  ; 与 plugins 插件）本身三面零覆盖——卸载 RMDir /r
  ; 连带删笔记与写作工具本地数据库、会话、设置、
  ; 主题、模板与插件，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\Notion"
  ${OrIf} ${DIR} == "$R3\Evernote"
  ${OrIf} ${DIR} == "$R3\Typora"
  ${OrIf} ${DIR} == "$R3\calibre"
    StrCpy $R0 1
  ${EndIf}
  ; Jupyterconda用户数据根精确同拒（第三百一十二批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\.jupyter
  ; （config/kernels）、$R3\jupyter
  ; （runtime/config，$R3=APPDATA）、
  ; $PROFILE\miniconda3 与
  ; $PROFILE\anaconda3（envs/packages）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; 配置与整套 Python 环境，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\.jupyter"
  ${OrIf} ${DIR} == "$R3\jupyter"
  ${OrIf} ${DIR} == "$PROFILE\miniconda3"
  ${OrIf} ${DIR} == "$PROFILE\anaconda3"
    StrCpy $R0 1
  ${EndIf}
  ; NavicatMobaXterm用户数据根精确同拒（第三百一十三批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\Navicat
  ; （连接配置）、$R3\PremiumSoft\Navicat
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\MobaXterm（会话/宏）与
  ; $R3\MobaXterm（配置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; 数据库/远程会话与凭证，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\Navicat"
  ${OrIf} ${DIR} == "$R3\PremiumSoft\Navicat"
  ${OrIf} ${DIR} == "$PROFILE\Documents\MobaXterm"
  ${OrIf} ${DIR} == "$R3\MobaXterm"
    StrCpy $R0 1
  ${EndIf}
  ; ResolumevMix用户数据根精确同拒（第三百一十四批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\Resolume Arena
  ; （演出工程）、$R3\Resolume Arena
  ; （偏好，$R3=APPDATA）、
  ; $PROFILE\Documents\vMix（预设）与
  ; $R3\vMix（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; 现场演出工程/预设与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\Resolume Arena"
  ${OrIf} ${DIR} == "$R3\Resolume Arena"
  ${OrIf} ${DIR} == "$PROFILE\Documents\vMix"
  ${OrIf} ${DIR} == "$R3\vMix"
    StrCpy $R0 1
  ${EndIf}
  ; TouchDesignerMadMapper用户数据根精确同拒（第三百一十五批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\Derivative
  ; （工程）、$R3\Derivative
  ; （偏好，$R3=APPDATA）、
  ; $PROFILE\Documents\MadMapper（演出）与
  ; $R3\MadMapper（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; 现场演出工程与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\Derivative"
  ${OrIf} ${DIR} == "$R3\Derivative"
  ${OrIf} ${DIR} == "$PROFILE\Documents\MadMapper"
  ${OrIf} ${DIR} == "$R3\MadMapper"
    StrCpy $R0 1
  ${EndIf}
  ; BitwigReason用户数据根精确同拒（第三百一十六批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\Bitwig Studio
  ; （工程）、$R3\Bitwig Studio
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\Reason（歌曲）与
  ; $R3\Reason（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; 音乐工程与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\Bitwig Studio"
  ${OrIf} ${DIR} == "$R3\Bitwig Studio"
  ${OrIf} ${DIR} == "$PROFILE\Documents\Reason"
  ${OrIf} ${DIR} == "$R3\Reason"
    StrCpy $R0 1
  ${EndIf}
  ; KiCadEAGLE用户数据根精确同拒（第三百一十七批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\KiCad
  ; （工程）、$R3\kicad
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\EAGLE（工程）与
  ; $R3\Eagle（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; 电路板工程与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\KiCad"
  ${OrIf} ${DIR} == "$R3\kicad"
  ${OrIf} ${DIR} == "$PROFILE\Documents\EAGLE"
  ${OrIf} ${DIR} == "$R3\Eagle"
    StrCpy $R0 1
  ${EndIf}
  ; AltiumDipTrace用户数据根精确同拒（第三百一十八批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\Altium
  ; （工程）、$R3\Altium
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\DipTrace（工程）与
  ; $R3\DipTrace（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; 电路板工程与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\Altium"
  ${OrIf} ${DIR} == "$R3\Altium"
  ${OrIf} ${DIR} == "$PROFILE\Documents\DipTrace"
  ${OrIf} ${DIR} == "$R3\DipTrace"
    StrCpy $R0 1
  ${EndIf}
  ; OrCADEasyEDA用户数据根精确同拒（第三百一十九批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\OrCAD
  ; （工程）、$R3\OrCAD
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\EasyEDA（工程）与
  ; $R3\EasyEDA（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; 电路板工程与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\OrCAD"
  ${OrIf} ${DIR} == "$R3\OrCAD"
  ${OrIf} ${DIR} == "$PROFILE\Documents\EasyEDA"
  ${OrIf} ${DIR} == "$R3\EasyEDA"
    StrCpy $R0 1
  ${EndIf}
  ; PADSZuken用户数据根精确同拒（第三百二十批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\PADS
  ; （工程）、$R3\PADS
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\Zuken（工程）与
  ; $R3\Zuken（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; 电路板工程与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\PADS"
  ${OrIf} ${DIR} == "$R3\PADS"
  ${OrIf} ${DIR} == "$PROFILE\Documents\Zuken"
  ${OrIf} ${DIR} == "$R3\Zuken"
    StrCpy $R0 1
  ${EndIf}
  ; XpeditionDesignSpark用户数据根精确同拒（第三百二十一批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\Xpedition
  ; （工程）、$R3\Xpedition
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\DesignSpark（工程）与
  ; $R3\DesignSpark（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; 电路板工程与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\Xpedition"
  ${OrIf} ${DIR} == "$R3\Xpedition"
  ${OrIf} ${DIR} == "$PROFILE\Documents\DesignSpark"
  ${OrIf} ${DIR} == "$R3\DesignSpark"
    StrCpy $R0 1
  ${EndIf}
  ; AllegroPulsonix用户数据根精确同拒（第三百二十二批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\Allegro
  ; （工程）、$R3\Allegro
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\Pulsonix（工程）与
  ; $R3\Pulsonix（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; 电路板工程与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\Allegro"
  ${OrIf} ${DIR} == "$R3\Allegro"
  ${OrIf} ${DIR} == "$PROFILE\Documents\Pulsonix"
  ${OrIf} ${DIR} == "$R3\Pulsonix"
    StrCpy $R0 1
  ${EndIf}
  ; CircuitMakerEPLAN用户数据根精确同拒（第三百二十三批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\CircuitMaker
  ; （工程）、$R3\CircuitMaker
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\EPLAN（工程）与
  ; $R3\EPLAN（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; 电路板/电气工程与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\CircuitMaker"
  ${OrIf} ${DIR} == "$R3\CircuitMaker"
  ${OrIf} ${DIR} == "$PROFILE\Documents\EPLAN"
  ${OrIf} ${DIR} == "$R3\EPLAN"
    StrCpy $R0 1
  ${EndIf}
  ; LibreCADQCAD用户数据根精确同拒（第三百二十四批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\LibreCAD
  ; （图纸）、$R3\LibreCAD
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\QCAD（图纸）与
  ; $R3\QCAD（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAD 图纸与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\LibreCAD"
  ${OrIf} ${DIR} == "$R3\LibreCAD"
  ${OrIf} ${DIR} == "$PROFILE\Documents\QCAD"
  ${OrIf} ${DIR} == "$R3\QCAD"
    StrCpy $R0 1
  ${EndIf}
  ; DraftSightZWCAD用户数据根精确同拒（第三百二十五批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\DraftSight
  ; （图纸）、$R3\DraftSight
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\ZWCAD（图纸）与
  ; $R3\ZWCAD（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAD 图纸与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\DraftSight"
  ${OrIf} ${DIR} == "$R3\DraftSight"
  ${OrIf} ${DIR} == "$PROFILE\Documents\ZWCAD"
  ${OrIf} ${DIR} == "$R3\ZWCAD"
    StrCpy $R0 1
  ${EndIf}
  ; nanoCADSolidWorks用户数据根精确同拒（第三百二十六批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\nanoCAD
  ; （图纸）、$R3\nanoCAD
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\SolidWorks（图纸）与
  ; $R3\SolidWorks（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAD 图纸与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\nanoCAD"
  ${OrIf} ${DIR} == "$R3\nanoCAD"
  ${OrIf} ${DIR} == "$PROFILE\Documents\SolidWorks"
  ${OrIf} ${DIR} == "$R3\SolidWorks"
    StrCpy $R0 1
  ${EndIf}
  ; GstarCADCAXA用户数据根精确同拒（第三百二十七批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\GstarCAD
  ; （图纸）、$R3\GstarCAD
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\CAXA（图纸）与
  ; $R3\CAXA（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAD 图纸与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\GstarCAD"
  ${OrIf} ${DIR} == "$R3\GstarCAD"
  ${OrIf} ${DIR} == "$PROFILE\Documents\CAXA"
  ${OrIf} ${DIR} == "$R3\CAXA"
    StrCpy $R0 1
  ${EndIf}
  ; AutoCADArchiCAD用户数据根精确同拒（第三百二十八批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\AutoCAD
  ; （图纸）、$R3\AutoCAD
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\ArchiCAD（图纸）与
  ; $R3\ArchiCAD（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAD 图纸与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\AutoCAD"
  ${OrIf} ${DIR} == "$R3\AutoCAD"
  ${OrIf} ${DIR} == "$PROFILE\Documents\ArchiCAD"
  ${OrIf} ${DIR} == "$R3\ArchiCAD"
    StrCpy $R0 1
  ${EndIf}
  ; RhinoFusion360用户数据根精确同拒（第三百二十九批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\Rhino
  ; （模型）、$R3\Rhino
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\Fusion360（模型）与
  ; $R3\Fusion360（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAD 模型与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\Rhino"
  ${OrIf} ${DIR} == "$R3\Rhino"
  ${OrIf} ${DIR} == "$PROFILE\Documents\Fusion360"
  ${OrIf} ${DIR} == "$R3\Fusion360"
    StrCpy $R0 1
  ${EndIf}
  ; SolidEdgeInventor用户数据根精确同拒（第三百三十批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\SolidEdge
  ; （模型）、$R3\SolidEdge
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\Inventor（模型）与
  ; $R3\Inventor（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAD 模型与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\SolidEdge"
  ${OrIf} ${DIR} == "$R3\SolidEdge"
  ${OrIf} ${DIR} == "$PROFILE\Documents\Inventor"
  ${OrIf} ${DIR} == "$R3\Inventor"
    StrCpy $R0 1
  ${EndIf}
  ; CATIACreo用户数据根精确同拒（第三百三十一批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\CATIA
  ; （模型）、$R3\CATIA
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\Creo（模型）与
  ; $R3\Creo（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAD 模型与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\CATIA"
  ${OrIf} ${DIR} == "$R3\CATIA"
  ${OrIf} ${DIR} == "$PROFILE\Documents\Creo"
  ${OrIf} ${DIR} == "$R3\Creo"
    StrCpy $R0 1
  ${EndIf}
  ; NXZW3D用户数据根精确同拒（第三百三十二批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\NX
  ; （模型）、$R3\NX
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\ZW3D（模型）与
  ; $R3\ZW3D（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAD 模型与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\NX"
  ${OrIf} ${DIR} == "$R3\NX"
  ${OrIf} ${DIR} == "$PROFILE\Documents\ZW3D"
  ${OrIf} ${DIR} == "$R3\ZW3D"
    StrCpy $R0 1
  ${EndIf}
  ; TurboCADIronCAD用户数据根精确同拒（第三百三十三批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\TurboCAD
  ; （图纸）、$R3\TurboCAD
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\IronCAD（模型）与
  ; $R3\IronCAD（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAD 图纸、模型与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\TurboCAD"
  ${OrIf} ${DIR} == "$R3\TurboCAD"
  ${OrIf} ${DIR} == "$PROFILE\Documents\IronCAD"
  ${OrIf} ${DIR} == "$R3\IronCAD"
    StrCpy $R0 1
  ${EndIf}
  ; AlibreKeyCreator用户数据根精确同拒（第三百三十四批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\Alibre
  ; （模型）、$R3\Alibre
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\KeyCreator（模型）与
  ; $R3\KeyCreator（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAD 模型、图纸与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\Alibre"
  ${OrIf} ${DIR} == "$R3\Alibre"
  ${OrIf} ${DIR} == "$PROFILE\Documents\KeyCreator"
  ${OrIf} ${DIR} == "$R3\KeyCreator"
    StrCpy $R0 1
  ${EndIf}
  ; MastercamGibbsCAM用户数据根精确同拒（第三百三十五批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\Mastercam
  ; （模型）、$R3\Mastercam
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\GibbsCAM（模型）与
  ; $R3\GibbsCAM（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAM 模型、刀路与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\Mastercam"
  ${OrIf} ${DIR} == "$R3\Mastercam"
  ${OrIf} ${DIR} == "$PROFILE\Documents\GibbsCAM"
  ${OrIf} ${DIR} == "$R3\GibbsCAM"
    StrCpy $R0 1
  ${EndIf}
  ; PowerMillFeatureCAM用户数据根精确同拒（第三百三十六批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\PowerMill
  ; （模型）、$R3\PowerMill
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\FeatureCAM（模型）与
  ; $R3\FeatureCAM（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAM 模型、刀路与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\PowerMill"
  ${OrIf} ${DIR} == "$R3\PowerMill"
  ${OrIf} ${DIR} == "$PROFILE\Documents\FeatureCAM"
  ${OrIf} ${DIR} == "$R3\FeatureCAM"
    StrCpy $R0 1
  ${EndIf}
  ; ESPRITEdgecam用户数据根精确同拒（第三百三十七批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\ESPRIT
  ; （模型）、$R3\ESPRIT
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\Edgecam（模型）与
  ; $R3\Edgecam（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAM 模型、刀路与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\ESPRIT"
  ${OrIf} ${DIR} == "$R3\ESPRIT"
  ${OrIf} ${DIR} == "$PROFILE\Documents\Edgecam"
  ${OrIf} ${DIR} == "$R3\Edgecam"
    StrCpy $R0 1
  ${EndIf}
  ; SolidCAMCAMWorks用户数据根精确同拒（第三百三十八批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\SolidCAM
  ; （模型）、$R3\SolidCAM
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\CAMWorks（模型）与
  ; $R3\CAMWorks（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAM 模型、刀路与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\SolidCAM"
  ${OrIf} ${DIR} == "$R3\SolidCAM"
  ${OrIf} ${DIR} == "$PROFILE\Documents\CAMWorks"
  ${OrIf} ${DIR} == "$R3\CAMWorks"
    StrCpy $R0 1
  ${EndIf}
  ; hyperMILLWorkNC用户数据根精确同拒（第三百三十九批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\hyperMILL
  ; （模型）、$R3\hyperMILL
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\WorkNC（模型）与
  ; $R3\WorkNC（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAM 模型、刀路与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\hyperMILL"
  ${OrIf} ${DIR} == "$R3\hyperMILL"
  ${OrIf} ${DIR} == "$PROFILE\Documents\WorkNC"
  ${OrIf} ${DIR} == "$R3\WorkNC"
    StrCpy $R0 1
  ${EndIf}
  ; TebisCimatron用户数据根精确同拒（第三百四十批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\Tebis
  ; （模型）、$R3\Tebis
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\Cimatron（模型）与
  ; $R3\Cimatron（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAM 模型、刀路与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\Tebis"
  ${OrIf} ${DIR} == "$R3\Tebis"
  ${OrIf} ${DIR} == "$PROFILE\Documents\Cimatron"
  ${OrIf} ${DIR} == "$R3\Cimatron"
    StrCpy $R0 1
  ${EndIf}
  ; VISIAlphacam用户数据根精确同拒（第三百四十一批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\VISI
  ; （模型）、$R3\VISI
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\Alphacam（模型）与
  ; $R3\Alphacam（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAM 模型、刀路与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\VISI"
  ${OrIf} ${DIR} == "$R3\VISI"
  ${OrIf} ${DIR} == "$PROFILE\Documents\Alphacam"
  ${OrIf} ${DIR} == "$R3\Alphacam"
    StrCpy $R0 1
  ${EndIf}
  ; TopSolidSURFCAM用户数据根精确同拒（第三百四十二批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\TopSolid
  ; （模型）、$R3\TopSolid
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\SURFCAM（模型）与
  ; $R3\SURFCAM（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAM 模型、刀路与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\TopSolid"
  ${OrIf} ${DIR} == "$R3\TopSolid"
  ${OrIf} ${DIR} == "$PROFILE\Documents\SURFCAM"
  ${OrIf} ${DIR} == "$R3\SURFCAM"
    StrCpy $R0 1
  ${EndIf}
  ; SprutCAMDeskProto用户数据根精确同拒（第三百四十三批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\SprutCAM
  ; （模型）、$R3\SprutCAM
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\DeskProto（模型）与
  ; $R3\DeskProto（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAM 模型、刀路与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\SprutCAM"
  ${OrIf} ${DIR} == "$R3\SprutCAM"
  ${OrIf} ${DIR} == "$PROFILE\Documents\DeskProto"
  ${OrIf} ${DIR} == "$R3\DeskProto"
    StrCpy $R0 1
  ${EndIf}
  ; BobCADArtCAM用户数据根精确同拒（第三百四十四批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\BobCAD
  ; （模型）、$R3\BobCAD
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\ArtCAM（模型）与
  ; $R3\ArtCAM（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAM 模型、刀路与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\BobCAD"
  ${OrIf} ${DIR} == "$R3\BobCAD"
  ${OrIf} ${DIR} == "$PROFILE\Documents\ArtCAM"
  ${OrIf} ${DIR} == "$R3\ArtCAM"
    StrCpy $R0 1
  ${EndIf}
  ; CarvecoSheetCAM用户数据根精确同拒（第三百四十五批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$PROFILE\Documents\Carveco
  ; （模型）、$R3\Carveco
  ; （设置，$R3=APPDATA）、
  ; $PROFILE\Documents\SheetCAM（模型）与
  ; $R3\SheetCAM（设置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; CAM 模型、刀路与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ${If} ${DIR} == "$PROFILE\Documents\Carveco"
  ${OrIf} ${DIR} == "$R3\Carveco"
  ${OrIf} ${DIR} == "$PROFILE\Documents\SheetCAM"
  ${OrIf} ${DIR} == "$R3\SheetCAM"
    StrCpy $R0 1
  ${EndIf}
  ; 通讯与媒体工具数据根精确同拒（第一百九十批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Telegram Desktop（Telegram Desktop tdata
  ; 会话、缓存与设置）、$R3\Signal（Signal 本地
  ; 消息数据库、附件与配置）、$R3\Element
  ; （Element 会话、加密存储与偏好）与 $R3\Spotify
  ; （Spotify prefs、缓存与本地状态）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删通讯与媒体工具会话、
  ; 本地数据库、附件、设置与缓存，再无恢复。精确相等
  ; 即拒；专用子目录照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\Telegram Desktop"
  ${OrIf} ${DIR} == "$R3\Signal"
  ${OrIf} ${DIR} == "$R3\Element"
  ${OrIf} ${DIR} == "$R3\Spotify"
    StrCpy $R0 1
  ${EndIf}
  ; 下载客户端数据根精确同拒（第一百九十一批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\qBittorrent（qBittorrent.ini 设置与 RSS）、
  ; $R3\uTorrent（settings.dat、resume.dat、dht.dat、
  ; rss.dat 与已载 .torrent 文件）、$R3\BitTorrent
  ; （settings.dat、resume.dat、dht.dat 与 rss.dat）
  ; 与 $R3\deluge（core.conf、auth、state 内
  ; .torrent 文件与 plugins）本身三面零覆盖——卸载
  ; RMDir /r 连带删下载客户端设置、续传状态、种子
  ; 元数据与插件，再无恢复。精确相等即拒；专用子
  ; 目录照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\qBittorrent"
  ${OrIf} ${DIR} == "$R3\uTorrent"
  ${OrIf} ${DIR} == "$R3\BitTorrent"
  ${OrIf} ${DIR} == "$R3\deluge"
    StrCpy $R0 1
  ${EndIf}
  ; 媒体播放器数据根精确同拒（第一百九十二批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\foobar2000（配置、播放列表与媒体库）、
  ; $R3\Kodi（userdata 设置、插件与数据库）、
  ; $R3\mpv（mpv.conf 与续播记录）与 $R3\AIMP
  ; （设置与播放列表）本身三面零覆盖——卸载
  ; RMDir /r 连带删媒体播放器设置、播放列表、媒体
  ; 库数据与续播状态，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\foobar2000"
  ${OrIf} ${DIR} == "$R3\Kodi"
  ${OrIf} ${DIR} == "$R3\mpv"
  ${OrIf} ${DIR} == "$R3\AIMP"
    StrCpy $R0 1
  ${EndIf}
  ; 文件管理器数据根精确同拒（第一百九十三批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\GHISLER（Total Commander 配置与插件设置）、
  ; $R3\XYplorer（配置、目录与会话状态）、
  ; $R3\doublecmd（Double Commander 配置与历史）与
  ; $R3\GPSoftware（Directory Opus 配置树）本身三面零
  ; 覆盖——卸载 RMDir /r 连带删文件管理器设置、
  ; 目录、历史与会话状态，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\GHISLER"
  ${OrIf} ${DIR} == "$R3\XYplorer"
  ${OrIf} ${DIR} == "$R3\doublecmd"
  ${OrIf} ${DIR} == "$R3\GPSoftware"
    StrCpy $R0 1
  ${EndIf}
  ; 压缩工具数据根精确同拒（第一百九十四批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\WinRAR（配置、主题与注册密钥）、
  ; $R3\PeaZip（配置与书签）、
  ; $R3\Bandizip（配置与历史）与
  ; $R3\IZArc（配置与收藏）本身三面零
  ; 覆盖——卸载 RMDir /r 连带删压缩工具设置、
  ; 书签、历史与注册数据，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\WinRAR"
  ${OrIf} ${DIR} == "$R3\PeaZip"
  ${OrIf} ${DIR} == "$R3\Bandizip"
  ${OrIf} ${DIR} == "$R3\IZArc"
    StrCpy $R0 1
  ${EndIf}
  ; 桌面效率工具数据根精确同拒（第一百九十五批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Everything（搜索索引与配置）、
  ; $R3\Listary（启动器配置与历史）、
  ; $R3\Ditto（剪贴板历史数据库）与
  ; $R3\Greenshot（截图配置与历史）本身三面零
  ; 覆盖——卸载 RMDir /r 连带删搜索索引、启动器与
  ; 截图历史及剪贴板历史数据库，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\Everything"
  ${OrIf} ${DIR} == "$R3\Listary"
  ${OrIf} ${DIR} == "$R3\Ditto"
  ${OrIf} ${DIR} == "$R3\Greenshot"
    StrCpy $R0 1
  ${EndIf}
  ; 远程连接工具数据根精确同拒（第一百九十六批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\FileZilla（站点管理器条目、最近服务器与设置）、
  ; $R3\Cyberduck（书签、历史与连接配置）、
  ; $R3\mRemoteNG（连接树 confCons.xml 与已存凭据）与
  ; $R3\Termius（主机、密钥、身份与片段库）本身三面零
  ; 覆盖——卸载 RMDir /r 连带删已存站点、书签、连接树
  ; 与主机密钥库，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\FileZilla"
  ${OrIf} ${DIR} == "$R3\Cyberduck"
  ${OrIf} ${DIR} == "$R3\mRemoteNG"
  ${OrIf} ${DIR} == "$R3\Termius"
    StrCpy $R0 1
  ${EndIf}
  ; 切片工具数据根精确同拒（第一百九十七批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\PrusaSlicer（打印机、耗材与打印预设及快照）、
  ; $R3\BambuStudio（用户预设与 BambuStudio.conf）、
  ; $R3\OrcaSlicer（用户预设与 OrcaSlicer.conf）与
  ; $R3\cura（UltiMaker Cura 按版本配置、材料与质量
  ; 预设）本身三面零覆盖——卸载 RMDir /r 连带删调校
  ; 好的打印机、耗材与工艺预设，再无恢复。精确相等
  ; 即拒；专用子目录照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\PrusaSlicer"
  ${OrIf} ${DIR} == "$R3\BambuStudio"
  ${OrIf} ${DIR} == "$R3\OrcaSlicer"
  ${OrIf} ${DIR} == "$R3\cura"
    StrCpy $R0 1
  ${EndIf}
  ; 音频制作工具数据根精确同拒（第一百九十八批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\REAPER（配置、FX 链、键位与模板）、
  ; $R3\Ableton（Live 各版本偏好、模板与撤销历史）、
  ; $R3\Steinberg（Cubase 等程序设置与预设）与
  ; $R3\PreSonus（Studio One 各版本设置与许可）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删调校好的
  ; 音频/MIDI 设置、预设与模板，再无恢复。精确相等
  ; 即拒；专用子目录照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\REAPER"
  ${OrIf} ${DIR} == "$R3\Ableton"
  ${OrIf} ${DIR} == "$R3\Steinberg"
  ${OrIf} ${DIR} == "$R3\PreSonus"
    StrCpy $R0 1
  ${EndIf}
  ; 工程设计工具数据根精确同拒（第一百九十九批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\FreeCAD（user.cfg/system.cfg、宏与工作台）、
  ; $R3\QGIS（QGIS3 用户配置档、插件、模板与处理
  ; 模型）、$R3\SketchUp（各版本模板、材质、样式、
  ; 组件与插件）与 $R3\kicad（各版本设置与全局
  ; 符号/封装库表）本身三面零覆盖——卸载 RMDir /r
  ; 连带删调校好的设计设置、配置档、模板与库表，
  ; 再无恢复。精确相等即拒；专用子目录照常放行。
  ; $R3 空串不误拒。
  ${If} ${DIR} == "$R3\FreeCAD"
  ${OrIf} ${DIR} == "$R3\QGIS"
  ${OrIf} ${DIR} == "$R3\SketchUp"
  ${OrIf} ${DIR} == "$R3\kicad"
    StrCpy $R0 1
  ${EndIf}
  ; 数据库工具数据根精确同拒（第二百批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\DBeaverData（DBeaver 工作区：项目连接配置、
  ; 脚本、图与驱动）、$R3\pgAdmin（pgadmin4.db
  ; 服务器登记/设置与日志）、$R3\MongoDB Compass
  ; （收藏连接、查询历史与保存聚合）与
  ; $R3\HeidiSQL（tabs.ini 标签恢复、Backups 与
  ; Sessionlogs）本身三面零覆盖——卸载 RMDir /r
  ; 连带删数据库连接配置、脚本与查询历史，再无
  ; 恢复。精确相等即拒；专用子目录照常放行。
  ; $R3 空串不误拒。
  ${If} ${DIR} == "$R3\DBeaverData"
  ${OrIf} ${DIR} == "$R3\pgAdmin"
  ${OrIf} ${DIR} == "$R3\MongoDB Compass"
  ${OrIf} ${DIR} == "$R3\HeidiSQL"
    StrCpy $R0 1
  ${EndIf}
  ; API 测试工具数据根精确同拒（第二百零一批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Postman（集合、工作区与请求历史）、
  ; $R3\Insomnia（工作区、请求集合与环境配置）、
  ; $R3\Apifox（项目、接口集合与环境配置）与
  ; $R3\Bruno（集合偏好、请求历史与环境配置）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删接口集合、
  ; 环境配置与请求历史，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\Postman"
  ${OrIf} ${DIR} == "$R3\Insomnia"
  ${OrIf} ${DIR} == "$R3\Apifox"
  ${OrIf} ${DIR} == "$R3\Bruno"
    StrCpy $R0 1
  ${EndIf}
  ; 文本编辑器工具数据根精确同拒（第二百零二批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Notepad++（配置、插件与未保存会话备份）、
  ; $R3\Sublime Text（设置、包与会话状态）、
  ; $R3\Atom（配置、包与项目状态）与
  ; $R3\Brackets（扩展、偏好与项目状态）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删编辑器配置、
  ; 插件扩展与未保存会话备份，再无恢复。精确相等
  ; 即拒；专用子目录照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\Notepad++"
  ${OrIf} ${DIR} == "$R3\Sublime Text"
  ${OrIf} ${DIR} == "$R3\Atom"
  ${OrIf} ${DIR} == "$R3\Brackets"
    StrCpy $R0 1
  ${EndIf}
  ; 远程桌面工具数据根精确同拒（第二百零三批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\AnyDesk（身份、地址簿与会话设置）、
  ; $R3\TeamViewer（伙伴列表、连接日志与设置）、
  ; $R3\RustDesk（配置、地址簿与会话状态）与
  ; $R3\Splashtop（账号/设备与连接设置）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删远程身份、
  ; 地址簿与会话设置，再无恢复。精确相等
  ; 即拒；专用子目录照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\AnyDesk"
  ${OrIf} ${DIR} == "$R3\TeamViewer"
  ${OrIf} ${DIR} == "$R3\RustDesk"
  ${OrIf} ${DIR} == "$R3\Splashtop"
    StrCpy $R0 1
  ${EndIf}
  ; 密码保险库数据根精确同拒（第二百零四批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\LastPass（保险库缓存、账号与会话状态）、
  ; $R3\Dashlane（保险库数据、设备注册与设置）、
  ; $R3\NordPass（保险库数据与账号设置）与
  ; $R3\RoboForm（密码卡、身份与设置）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删保险库缓存、
  ; 账号状态与设置，再无恢复。精确相等
  ; 即拒；专用子目录照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\LastPass"
  ${OrIf} ${DIR} == "$R3\Dashlane"
  ${OrIf} ${DIR} == "$R3\NordPass"
  ${OrIf} ${DIR} == "$R3\RoboForm"
    StrCpy $R0 1
  ${EndIf}
  ; 加密货币钱包数据根精确同拒（第二百零五批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Exodus（加密钱包、资产与账号状态）、
  ; $R3\Electrum（钱包文件、密钥与设置）、
  ; $R3\Ledger Live（账户、设备与设置）与
  ; $R3\Sparrow（钱包、密钥库与设置）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删钱包文件、
  ; 密钥与账户状态，再无恢复。精确相等
  ; 即拒；专用子目录照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\Exodus"
  ${OrIf} ${DIR} == "$R3\Electrum"
  ${OrIf} ${DIR} == "$R3\Ledger Live"
  ${OrIf} ${DIR} == "$R3\Sparrow"
    StrCpy $R0 1
  ${EndIf}
  ; VPN客户端数据根精确同拒（第二百零六批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\Mullvad VPN（守护进程设置与
  ; gui_settings.json）、$R4\NordVPN（应用缓存、
  ; 账号与设置状态）、$R4\ProtonVPN（应用日志、
  ; 会话与设置）与 $R4\ExpressVPN（应用日志、
  ; 账号与设置状态）本身三面零覆盖——卸载
  ; RMDir /r 连带删 VPN 账号、会话与设置状态，
  ; 再无恢复。精确相等即拒；专用子目录照常
  ; 放行。$R4 空串不误拒。
  ${If} ${DIR} == "$R4\Mullvad VPN"
  ${OrIf} ${DIR} == "$R4\NordVPN"
  ${OrIf} ${DIR} == "$R4\ProtonVPN"
  ${OrIf} ${DIR} == "$R4\ExpressVPN"
    StrCpy $R0 1
  ${EndIf}
  ; 云同步客户端数据根精确同拒（第二百零七批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\Dropbox（info.json 账号/host 与同步
  ; 实例状态）、$R4\Google\DriveFS（账号缓存、
  ; 离线文件与 lost_and_found）、$R4\Box\Box
  ; （data 同步库、cache 离线缓存与 logs）与
  ; $R4\Mega Limited\MEGAsync（同步状态库与
  ; 加密配置）本身三面零覆盖——卸载 RMDir /r
  ; 连带删同步账号、实例与离线文件状态，再无
  ; 恢复。精确相等即拒；专用子目录照常放行。
  ; $R4 空串不误拒。
  ${If} ${DIR} == "$R4\Dropbox"
  ${OrIf} ${DIR} == "$R4\Google\DriveFS"
  ${OrIf} ${DIR} == "$R4\Box\Box"
  ${OrIf} ${DIR} == "$R4\Mega Limited\MEGAsync"
    StrCpy $R0 1
  ${EndIf}
  ; 备份客户端数据根精确同拒（第二百零八批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R7\Backblaze（bzdata 设置、文件清单与恢复
  ; 状态）、$R7\Acronis（各服务日志、镜像与
  ; InstallationCache）、$R7\Veeam（Endpoint 作业
  ; 配置、日志与 CBT 状态）与 $R7\CrashPlan
  ; （.identity 身份文件、cache 文件/版本清单与
  ; 日志）本身三面零覆盖——卸载 RMDir /r 连带删
  ; 备份作业、身份、目录清单与恢复状态，再无
  ; 恢复。精确相等即拒；专用子目录照常放行。
  ; $R7 空串不误拒。
  ${If} ${DIR} == "$R7\Backblaze"
  ${OrIf} ${DIR} == "$R7\Acronis"
  ${OrIf} ${DIR} == "$R7\Veeam"
  ${OrIf} ${DIR} == "$R7\CrashPlan"
    StrCpy $R0 1
  ${EndIf}
  ; 端点安全客户端数据根精确同拒（第二百零九批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R7\Malwarebytes（MBAMService 与
  ; MBAMInstallerService 全局应用数据）、
  ; $R7\Kaspersky Lab（trace/dump、报告与 QB
  ; 隔离备份）、$R7\Sophos（Endpoint Defense
  ; 取证快照与 AutoUpdate 仓库）与
  ; $R7\AVAST Software（Avast 扫描报告与日志）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删防护
  ; 状态、隔离、报告与更新数据，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; $R7 空串不误拒。
  ${If} ${DIR} == "$R7\Malwarebytes"
  ${OrIf} ${DIR} == "$R7\Kaspersky Lab"
  ${OrIf} ${DIR} == "$R7\Sophos"
  ${OrIf} ${DIR} == "$R7\AVAST Software"
    StrCpy $R0 1
  ${EndIf}
  ; 游戏存档与世界数据根精确同拒（第二百一十批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\.minecraft（Minecraft 世界存档、资源包
  ; 与截图）、$R3\Factorio（存档、模组与配置）、
  ; $R3\StardewValley（农场存档）与 $R3\Ryujinx
  ; （模拟器存档、固件密钥与配置）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删世界、存档与
  ; 模组，再无恢复。精确相等即拒；专用子目录
  ; 照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\.minecraft"
  ${OrIf} ${DIR} == "$R3\Factorio"
  ${OrIf} ${DIR} == "$R3\StardewValley"
  ${OrIf} ${DIR} == "$R3\Ryujinx"
    StrCpy $R0 1
  ${EndIf}
  ; 财务记账客户端数据根精确同拒（第二百一十一批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\GnuCash（用户数据、已存报表与配置）、
  ; $R3\Quicken（应用数据）、$R7\Intuit
  ; （QuickBooks 版本与公司文件目录）与 $R7\Sage
  ; （Sage 50 Accounts 数据）本身三面零覆盖——
  ; 卸载 RMDir /r 连带删账本、公司文件与记账
  ; 状态，再无恢复。精确相等即拒；专用子目录
  ; 照常放行。$R3/$R7 空串不误拒。
  ${If} ${DIR} == "$R3\GnuCash"
  ${OrIf} ${DIR} == "$R3\Quicken"
  ${OrIf} ${DIR} == "$R7\Intuit"
  ${OrIf} ${DIR} == "$R7\Sage"
    StrCpy $R0 1
  ${EndIf}
  ; 图片查看与管理工具数据根精确同拒（第二百一十二批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\IrfanView（i_view32.ini 设置与最近文件）、
  ; $R3\XnViewMP（xnview.ini 设置、快捷键与目录
  ; 数据库）、$R3\FastStone（FSIV 设置与历史
  ; 数据库）与 $R3\digikam（内部配置与下载模型）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删查看器
  ; 设置、目录与历史数据库，再无恢复。精确相等
  ; 即拒；专用子目录照常放行。$R3 空串不误拒。
  ${If} ${DIR} == "$R3\IrfanView"
  ${OrIf} ${DIR} == "$R3\XnViewMP"
  ${OrIf} ${DIR} == "$R3\FastStone"
  ${OrIf} ${DIR} == "$R3\digikam"
    StrCpy $R0 1
  ${EndIf}
  ; 虚拟化与模拟器数据根精确同拒（第二百一十三批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $PROFILE\.VirtualBox（VirtualBox.xml 全局设置
  ; 与已注册虚拟机清单）、$R3\VMware
  ; （preferences.ini 偏好与清单）、
  ; $R7\BlueStacks_nxt（Engine 实例 Data.vhdx 与
  ; bluestacks.conf）与 $R4\Genymobile
  ; （Genymotion 用户目录虚拟设备与日志）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删虚拟机与模拟器
  ; 注册、偏好与实例磁盘，再无恢复。精确相等
  ; 即拒；专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$PROFILE\.VirtualBox"
  ${OrIf} ${DIR} == "$R3\VMware"
  ${OrIf} ${DIR} == "$R7\BlueStacks_nxt"
  ${OrIf} ${DIR} == "$R4\Genymobile"
    StrCpy $R0 1
  ${EndIf}
  ; 截图工具数据根精确同拒（第二百一十四批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $DOCUMENTS\ShareX（ApplicationConfig 与
  ; HotkeysConfig 设置与截图历史）、$R3\flameshot
  ; （flameshot.ini 配置）、$R4\TechSmith
  ; （Snagit 用户设置与 DataStore 自动保存捕获）与
  ; $R3\PicPick（picpick.ini 设置）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删截图设置、历史与
  ; 自动保存捕获，再无恢复。精确相等即拒；专用
  ; 子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$DOCUMENTS\ShareX"
  ${OrIf} ${DIR} == "$R3\flameshot"
  ${OrIf} ${DIR} == "$R4\TechSmith"
  ${OrIf} ${DIR} == "$R3\PicPick"
    StrCpy $R0 1
  ${EndIf}
  ; PDF 阅读与编辑工具数据根精确同拒（第二百一十五批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Foxit Software（Foxit PDF Reader/Editor
  ; 预定义文本与设置）、$R3\PDF-XChange（用户
  ; 数据、印章与脚本）、$R3\Nitro（Nitro PDF
  ; Creator 数据）与 $R4\PDF24（Toolbox
  ; WebView2 用户数据与崩溃转储）本身三面零覆盖
  ; ——卸载 RMDir /r 连带删 PDF 工具设置、印章、
  ; 脚本与 Toolbox 数据，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\Foxit Software"
  ${OrIf} ${DIR} == "$R3\PDF-XChange"
  ${OrIf} ${DIR} == "$R3\Nitro"
  ${OrIf} ${DIR} == "$R4\PDF24"
    StrCpy $R0 1
  ${EndIf}
  ; 游戏启动器数据根精确同拒（第二百一十六批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\EpicGamesLauncher（Epic Games Launcher 的
  ; Saved 配置、日志与 webcache）、$R4\Battle.net
  ; （Battle.net 应用本地数据与缓存）、
  ; $R4\Ubisoft Game Launcher（Ubisoft Connect
  ; 缓存、设置与日志）与 $R4\GOG.com（GOG Galaxy
  ; 的 storage、设置、数据库与 webcache）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删启动器设置、
  ; 库状态与本地数据，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R4\EpicGamesLauncher"
  ${OrIf} ${DIR} == "$R4\Battle.net"
  ${OrIf} ${DIR} == "$R4\Ubisoft Game Launcher"
  ${OrIf} ${DIR} == "$R4\GOG.com"
    StrCpy $R0 1
  ${EndIf}
  ; 科教创作工具数据根精确同拒（第二百一十七批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\OpenSCAD（用户配置与模板、配色）、
  ; $R4\MuseScore（MuseScore4 工作区、扩展与
  ; 本地乐谱副本）、$R3\Stellarium（config.ini
  ; 与用户数据、脚本）与 $R3\GeoGebra（Classic 6
  ; 设置）本身三面零覆盖——卸载 RMDir /r 连带删
  ; 工具设置、工作区与用户数据，再无恢复。精确
  ; 相等即拒；专用子目录照常放行。环境根空串
  ; 不误拒。
  ${If} ${DIR} == "$R4\OpenSCAD"
  ${OrIf} ${DIR} == "$R4\MuseScore"
  ${OrIf} ${DIR} == "$R3\Stellarium"
  ${OrIf} ${DIR} == "$R3\GeoGebra"
    StrCpy $R0 1
  ${EndIf}
  ; 视频剪辑工具数据根精确同拒（第二百一十八批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\kdenlive（素材库与特效模板）、
  ; $R3\LosslessCut（设置、快捷键、日志与缓存）、
  ; $R4\CapCut（User Data 草稿项目与缓存）与
  ; $R4\Meltytech（Shotcut 日志、缓存与预设）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删编辑器设置、
  ; 素材库、预设与草稿项目，再无恢复。精确相等即
  ; 拒；专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R4\kdenlive"
  ${OrIf} ${DIR} == "$R3\LosslessCut"
  ${OrIf} ${DIR} == "$R4\CapCut"
  ${OrIf} ${DIR} == "$R4\Meltytech"
    StrCpy $R0 1
  ${EndIf}
  ; RAW 照片编辑工具数据根精确同拒（第二百一十九批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\darktable（配置与图库数据库）、
  ; $R4\RawTherapee（设置与自定义处理配置文件）、
  ; $R4\CaptureOne（预设、工作区与目录备份）与
  ; $R4\DxO（PhotoLab 预设、光学模块与用户配置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删编辑器配置、
  ; 图库数据库、预设与备份，再无恢复。精确相等即
  ; 拒；专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R4\darktable"
  ${OrIf} ${DIR} == "$R4\RawTherapee"
  ${OrIf} ${DIR} == "$R4\CaptureOne"
  ${OrIf} ${DIR} == "$R4\DxO"
    StrCpy $R0 1
  ${EndIf}
  ; 思维导图与图表工具数据根精确同拒（第二百二十批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\draw.io（桌面版用户数据：config.json、编辑器
  ; 配置与设置、Local Storage、插件与备份）、
  ; $R3\Freeplane（按版本用户目录：auto.properties
  ; 设置与快捷键、脚本与日志）、$R3\yWorks\yEd
  ; （settings.xml、realizers.xml 与用户调色板）与
  ; $R4\TheBrain（MetaDB 元数据库、偏好与日志）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删图表与思维导图
  ; 工具设置、脚本、调色板与元数据库，再无恢复。精确
  ; 相等即拒；专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\draw.io"
  ${OrIf} ${DIR} == "$R3\Freeplane"
  ${OrIf} ${DIR} == "$R3\yWorks\yEd"
  ${OrIf} ${DIR} == "$R4\TheBrain"
    StrCpy $R0 1
  ${EndIf}
  ; 翻译工具数据根精确同拒（第二百二十一批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\OmegaT（配置目录：omegat.prefs 偏好、
  ; filters.xml、脚本与插件）、$R3\MemoQ（偏好、
  ; 停靠布局、忽略列表与 Log 日志）、$R3\Trados
  ; （Trados Studio 用户设置、用户配置文件与插件）
  ; 与 $R3\Virtaal（设置、tm.db 翻译记忆库与未保存
  ; 恢复副本）本身三面零覆盖——卸载 RMDir /r 连带删
  ; 翻译工具设置、翻译记忆、配置文件与插件，再无
  ; 恢复。精确相等即拒；专用子目录照常放行。环境根
  ; 空串不误拒。
  ${If} ${DIR} == "$R3\OmegaT"
  ${OrIf} ${DIR} == "$R3\MemoQ"
  ${OrIf} ${DIR} == "$R3\Trados"
  ${OrIf} ${DIR} == "$R3\Virtaal"
    StrCpy $R0 1
  ${EndIf}
  ; 家谱工具数据根精确同拒（第二百二十二批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\RootsMagic（RootsMagicUser.xml 程序设置、
  ; 文件夹设置与最近列表）、$R3\Calico Pie（Family
  ; Historian 设置）、$R3\Incline Software（Ancestral
  ; Quest ancquest.ini 设置）与 $R4\gramps（Gramps
  ; 用户目录：gramps.ini 偏好、grampsdb 家谱数据库与
  ; 插件）本身三面零覆盖——卸载 RMDir /r 连带删家谱
  ; 工具设置、数据库与插件，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\RootsMagic"
  ${OrIf} ${DIR} == "$R3\Calico Pie"
  ${OrIf} ${DIR} == "$R3\Incline Software"
  ${OrIf} ${DIR} == "$R4\gramps"
    StrCpy $R0 1
  ${EndIf}
  ; 文献管理工具数据根精确同拒（第二百二十三批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\EndNote（EndNote 偏好、Searches 保存检索与
  ; Logs）、$R3\Swiss Academic Software（Citavi
  ; StartupSettings 用户数据目录指针）、$R4\Mendeley
  ; Ltd（Mendeley Desktop 文库数据库与 Downloaded
  ; PDF）与 $R4\org.jabref（JabRef 备份、Lucene
  ; 全文索引与 ssl 存储）本身三面零覆盖——卸载
  ; RMDir /r 连带删文献管理工具设置、文库与备份，
  ; 再无恢复。精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\EndNote"
  ${OrIf} ${DIR} == "$R3\Swiss Academic Software"
  ${OrIf} ${DIR} == "$R4\Mendeley Ltd"
  ${OrIf} ${DIR} == "$R4\org.jabref"
    StrCpy $R0 1
  ${EndIf}
  ; 任务项目管理工具数据根精确同拒（第二百二十四批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Todoist（Todoist 桌面应用数据与离线
  ; 缓存）、$R3\Asana（Asana 桌面配置文件与
  ; 缓存）、$R3\ClickUp（ClickUp 桌面
  ; Preferences、剪贴板历史与缓存）与
  ; $R3\Linear（Linear 桌面 Cache、Code Cache
  ; 与 GPUCache）本身三面零覆盖——卸载
  ; RMDir /r 连带删任务项目管理工具设置、离线
  ; 数据与缓存，再无恢复。精确相等即拒；专用
  ; 子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\Todoist"
  ${OrIf} ${DIR} == "$R3\Asana"
  ${OrIf} ${DIR} == "$R3\ClickUp"
  ${OrIf} ${DIR} == "$R3\Linear"
    StrCpy $R0 1
  ${EndIf}
  ; 音乐流媒体客户端数据根精确同拒（第二百二十五批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\TIDAL（TIDAL 桌面设置与 Cache）、
  ; $R3\deezer-desktop（Deezer 桌面离线下载
  ; Cache）、$R4\Qobuz（Qobuz 桌面程序与数据）
  ; 与 $R4\Amazon Music（Amazon Music 本地 Data
  ; 缓存）本身三面零覆盖——卸载 RMDir /r 连带删
  ; 音乐流媒体客户端设置、离线数据与缓存，再无
  ; 恢复。精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\TIDAL"
  ${OrIf} ${DIR} == "$R3\deezer-desktop"
  ${OrIf} ${DIR} == "$R4\Qobuz"
  ${OrIf} ${DIR} == "$R4\Amazon Music"
    StrCpy $R0 1
  ${EndIf}
  ; 字幕编辑与转写工具数据根精确同拒（第二百二十六批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Subtitle Edit（Subtitle Edit 安装版数据
  ; 文件夹、设置与下载组件）、$R3\Aegisub
  ; （Aegisub 用户配置、自动备份与 automation
  ; 脚本）、$R3\Gaupol（Gaupol Windows 配置档
  ; 目录）与 $R4\Buzz（Buzz 转写模型缓存）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删字幕编辑与
  ; 转写工具设置、备份、脚本与模型缓存，再无
  ; 恢复。精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\Subtitle Edit"
  ${OrIf} ${DIR} == "$R3\Aegisub"
  ${OrIf} ${DIR} == "$R3\Gaupol"
  ${OrIf} ${DIR} == "$R4\Buzz"
    StrCpy $R0 1
  ${EndIf}
  ; 音乐库管理与标签工具数据根精确同拒（第二百二十七批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\MusicBee（MusicBee 设置、库偏好与插件）、
  ; $R3\Mp3tag（Mp3tag 标准安装配置文件夹）、
  ; $R3\MusicBrainz（Picard.ini 设置）与
  ; $R4\Strawberry（Strawberry 收藏封面与库
  ; 数据）本身三面零覆盖——卸载 RMDir /r 连带删
  ; 音乐库管理与标签工具设置、库数据、插件与
  ; 封面，再无恢复。精确相等即拒；专用子目录
  ; 照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\MusicBee"
  ${OrIf} ${DIR} == "$R3\Mp3tag"
  ${OrIf} ${DIR} == "$R3\MusicBrainz"
  ${OrIf} ${DIR} == "$R4\Strawberry"
    StrCpy $R0 1
  ${EndIf}
  ; RSS订阅阅读器数据根精确同拒（第二百二十八批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Fluent Reader（Fluent Reader 订阅与阅读
  ; 状态）、$R4\RSS Guard 5（RSS Guard 用户数据、
  ; 配置与数据库）、$R4\QuiteRss（QuiteRSS
  ; feeds.db 订阅数据库）与 $R4\FeedDemon
  ; （FeedDemon 订阅与 Watches 数据）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删 RSS 订阅阅读器
  ; 订阅、阅读状态、配置与数据库，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。环境根空串
  ; 不误拒。
  ${If} ${DIR} == "$R3\Fluent Reader"
  ${OrIf} ${DIR} == "$R4\RSS Guard 5"
  ${OrIf} ${DIR} == "$R4\QuiteRss"
  ${OrIf} ${DIR} == "$R4\FeedDemon"
    StrCpy $R0 1
  ${EndIf}
  ; 终端模拟器数据根精确同拒（第二百二十九批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\alacritty（Alacritty alacritty.toml
  ; 配置）、$R3\Tabby（Tabby config.yaml 配置档
  ; 与设置）、$R3\Hyper（Hyper .hyper.js 配置与
  ; 插件）与 $R3\electerm（electerm 已存连接、
  ; 设置与数据库）本身三面零覆盖——卸载 RMDir /r
  ; 连带删终端模拟器配置、配置档、插件、已存连接
  ; 与数据库，再无恢复。精确相等即拒；专用子目录
  ; 照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\alacritty"
  ${OrIf} ${DIR} == "$R3\Tabby"
  ${OrIf} ${DIR} == "$R3\Hyper"
  ${OrIf} ${DIR} == "$R3\electerm"
    StrCpy $R0 1
  ${EndIf}
  ; DJ软件数据根精确同拒（第二百三十批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\VirtualDJ（VirtualDJ database.xml
  ; 数据库、设置、播放列表与历史）、$R4\Serato
  ; （Serato 曲库数据库、历史与偏好）、
  ; $R4\Native Instruments\Traktor（Traktor
  ; 流媒体与分析数据）与 $R3\Pioneer\rekordbox6
  ; （rekordbox 曲库数据库、cue 点与播放列表）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删 DJ
  ; 曲库数据库、播放列表、cue 点、历史与设置，
  ; 再无恢复。精确相等即拒；专用子目录
  ; 照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R4\VirtualDJ"
  ${OrIf} ${DIR} == "$R4\Serato"
  ${OrIf} ${DIR} == "$R4\Native Instruments\Traktor"
  ${OrIf} ${DIR} == "$R3\Pioneer\rekordbox6"
    StrCpy $R0 1
  ${EndIf}
  ; 外设配置软件数据根精确同拒（第二百三十一批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\LGHUB（Logitech G HUB settings.db
  ; 设备配置与设置）、$R4\Razer（Razer Synapse
  ; 本地设备数据）、$R3\Corsair（CORSAIR iCUE
  ; 配置文件与 CUE Backup）与
  ; $R3\Elgato\StreamDeck（Stream Deck 配置
  ; 文件与配置备份）本身三面零覆盖——卸载
  ; RMDir /r 连带删外设配置、宏、灯效与设置，
  ; 再无恢复。精确相等即拒；专用子目录
  ; 照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R4\LGHUB"
  ${OrIf} ${DIR} == "$R4\Razer"
  ${OrIf} ${DIR} == "$R3\Corsair"
  ${OrIf} ${DIR} == "$R3\Elgato\StreamDeck"
    StrCpy $R0 1
  ${EndIf}
  ; 字体管理工具数据根精确同拒（第二百三十二批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\FontBase（FontBase 收藏、标签与设置）、
  ; $R4\Extensis\Connect Fonts（Connect Fonts
  ; 字体库）、$R4\Extensis\Suitcase Fusion
  ; （Suitcase Fusion 字体库）与
  ; $R3\Proxima Software\FontExpert（FontExpert
  ; 已知字体数据库与库数据）本身三面零覆盖——卸载
  ; RMDir /r 连带删字体收藏、字体库、标签与设置，
  ; 再无恢复。精确相等即拒；专用子目录
  ; 照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\FontBase"
  ${OrIf} ${DIR} == "$R4\Extensis\Connect Fonts"
  ${OrIf} ${DIR} == "$R4\Extensis\Suitcase Fusion"
  ${OrIf} ${DIR} == "$R3\Proxima Software\FontExpert"
    StrCpy $R0 1
  ${EndIf}
  ; 家庭媒体服务器数据根精确同拒（第二百三十三批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\Plex Media Server（Plex 媒体库数据库、
  ; 元数据与设置）、$R3\Emby-Server（Emby Server
  ; 配置、用户、数据库、插件与元数据）、
  ; $R7\Jellyfin\Server（Jellyfin 媒体库数据库、
  ; 配置与日志）与 $R7\UMS（Universal Media
  ; Server 配置档与媒体数据库）本身三面零覆盖——
  ; 卸载 RMDir /r 连带删媒体库数据库、元数据、用户
  ; 与服务器设置，再无恢复。精确相等即拒；专用
  ; 子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R4\Plex Media Server"
  ${OrIf} ${DIR} == "$R3\Emby-Server"
  ${OrIf} ${DIR} == "$R7\Jellyfin\Server"
  ${OrIf} ${DIR} == "$R7\UMS"
    StrCpy $R0 1
  ${EndIf}
  ; 业余无线电工具数据根精确同拒（第二百三十四批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\WSJT-X（WSJT-X 日志与可写文件）、
  ; $PROFILE\fldigi.files（fldigi 配置、宏与日志）、
  ; $R3\Log4OM2（Log4OM 配置与数据结构）与
  ; $R3\GridTracker2（GridTracker2 设置、备份日志
  ; 与呼号数据库）本身三面零覆盖——卸载 RMDir /r
  ; 连带删电台日志、配置、宏与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。环境根空串
  ; 不误拒。
  ${If} ${DIR} == "$R4\WSJT-X"
  ${OrIf} ${DIR} == "$PROFILE\fldigi.files"
  ${OrIf} ${DIR} == "$R3\Log4OM2"
  ${OrIf} ${DIR} == "$R3\GridTracker2"
    StrCpy $R0 1
  ${EndIf}
  ; 天文摄影工具数据根精确同拒（第二百三十五批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\NINA（N.I.N.A. 配置档、插件与日志）、
  ; $R4\siril（Siril 配置与标注星表）、
  ; $R3\SharpCap（拍摄配置档与传感器分析数据）与
  ; $R4\PHD2（暗场库、坏点图与日志）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删配置档、配置、
  ; 星表与校准数据，再无恢复。精确相等即拒；专用
  ; 子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R4\NINA"
  ${OrIf} ${DIR} == "$R4\siril"
  ${OrIf} ${DIR} == "$R3\SharpCap"
  ${OrIf} ${DIR} == "$R4\PHD2"
    StrCpy $R0 1
  ${EndIf}
  ; 标签打印工具数据根精确同拒（第二百三十六批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\DYMO（DYMO Connect 设置与重置文件夹）、
  ; $R7\NiceLabel（NiceLabel 系统文件夹与
  ; product.config）、$R7\Zebra Technologies
  ; （ZebraDesigner 3 系统数据）与 $R7\Brady Corp
  ; （Brady Workstation AddinsData、日志与 GHS
  ; 数据库）本身三面零覆盖——卸载 RMDir /r 连带删
  ; 设置、系统配置、插件数据与数据库，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。环境根空串
  ; 不误拒。
  ${If} ${DIR} == "$R4\DYMO"
  ${OrIf} ${DIR} == "$R7\NiceLabel"
  ${OrIf} ${DIR} == "$R7\Zebra Technologies"
  ${OrIf} ${DIR} == "$R7\Brady Corp"
    StrCpy $R0 1
  ${EndIf}
  ; 激光雕刻与CNC加工工具数据根精确同拒（第二百三十七批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\LightBurn（LightBurn 偏好与设备配置档）、
  ; $R3\xTool Creative Space（XCS 缓存与 Local
  ; Storage）、$R7\Vectric（VCarve 应用数据、刀具
  ; 数据库与后处理器）与 $R3\gSender（gSender
  ; 配置与日志）本身三面零覆盖——卸载 RMDir /r
  ; 连带删偏好、设备配置档、刀具数据库、后处理器
  ; 与机器配置，再无恢复。精确相等即拒；专用
  ; 子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R4\LightBurn"
  ${OrIf} ${DIR} == "$R3\xTool Creative Space"
  ${OrIf} ${DIR} == "$R7\Vectric"
  ${OrIf} ${DIR} == "$R3\gSender"
    StrCpy $R0 1
  ${EndIf}
  ; 无人机地面站与飞控配置工具数据根精确同拒（第二百三十八批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\org.qgroundcontrol（QGroundControl.ini
  ; 设置）、$R7\Mission Planner（跨用户地图/高程
  ; 缓存与参数缓存）、$R4\betaflight-configurator
  ; （NW.js User Data 配置）与 $R3\DJI Assistant 2
  ; （升级日志）本身三面零覆盖——卸载 RMDir /r
  ; 连带删地面站设置、缓存与日志，再无恢复。精确
  ; 相等即拒；专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\org.qgroundcontrol"
  ${OrIf} ${DIR} == "$R7\Mission Planner"
  ${OrIf} ${DIR} == "$R4\betaflight-configurator"
  ${OrIf} ${DIR} == "$R3\DJI Assistant 2"
    StrCpy $R0 1
  ${EndIf}
  ; 骑行训练与运动数据分析工具数据根精确同拒（第二百三十九批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\Zwift（Activities/Logs/Workouts）、
  ; $R3\TrainerRoad（本地应用数据）、
  ; $R3\goldencheetah.org（GoldenCheetah.ini 系统
  ; 设置）与 $R4\MyWhoosh（活动 FIT 缓存）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删训练活动、训练课、
  ; 设置与缓存，再无恢复。精确相等即拒；专用子目录
  ; 照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R4\Zwift"
  ${OrIf} ${DIR} == "$R3\TrainerRoad"
  ${OrIf} ${DIR} == "$R3\goldencheetah.org"
  ${OrIf} ${DIR} == "$R4\MyWhoosh"
    StrCpy $R0 1
  ${EndIf}
  ; 航空飞行计划与飞行模拟辅助工具数据根精确同拒（第二百四十批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\ABarthel（Little Navmap 设置/数据库/日志簿）、
  ; $R3\Navigraph Charts（window-state.json/logs）、
  ; $R3\Orbx\Volanta（logs/plugins）与 $R3\HiFi
  ; （Active Sky AS_FS 数据）本身三面零覆盖——卸载
  ; RMDir /r 连带删飞行计划、日志簿、设置、插件与
  ; 天气数据，再无恢复。精确相等即拒；专用子目录
  ; 照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\ABarthel"
  ${OrIf} ${DIR} == "$R3\Navigraph Charts"
  ${OrIf} ${DIR} == "$R3\Orbx\Volanta"
  ${OrIf} ${DIR} == "$R3\HiFi"
    StrCpy $R0 1
  ${EndIf}
  ; 棋类对弈与分析工具数据根精确同拒（第二百四十一批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\ChessBase（Engines.UCI 引擎设置）、
  ; $R3\Sabaki（围棋 SGF 编辑器设置/引擎/日志）、
  ; $R3\Ogatak（围棋 GUI 数据）与 $R3\HIARCS Chess
  ; （开局书/学习文件/自动保存棋局）本身三面零覆盖——卸载
  ; RMDir /r 连带删引擎设置、棋谱、分析数据与
  ; 开局书，再无恢复。精确相等即拒；专用子目录
  ; 照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\ChessBase"
  ${OrIf} ${DIR} == "$R3\Sabaki"
  ${OrIf} ${DIR} == "$R3\Ogatak"
  ${OrIf} ${DIR} == "$R3\HIARCS Chess"
    StrCpy $R0 1
  ${EndIf}
  ; 虚拟桌面跑团与地图制作工具数据根精确同拒（第二百四十二批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\SmiteWorks\Fantasy Grounds（战役/角色/扩展/
  ; 模块/规则集/棋子）、$R4\FoundryVTT（世界/模块/
  ; 系统/配置）、$R3\Dungeondraft（配置/素材包）与
  ; $R3\Wonderdraft（素材包/笔刷/主题）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删战役、世界、地图
  ; 素材与设置，再无恢复。精确相等即拒；专用子目录
  ; 照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\SmiteWorks\Fantasy Grounds"
  ${OrIf} ${DIR} == "$R4\FoundryVTT"
  ${OrIf} ${DIR} == "$R3\Dungeondraft"
  ${OrIf} ${DIR} == "$R3\Wonderdraft"
    StrCpy $R0 1
  ${EndIf}
  ; 游戏模组管理器工具数据根精确同拒（第二百四十三批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Vortex（模组档案/暂存/下载/配置）、
  ; $R3\r2modmanPlus-local（各游戏 profiles/缓存/
  ; 配置）、$R3\Thunderstore Mod Manager（DataFolder
  ; 各游戏 profiles/缓存）与 $R3\CurseForge（agent/
  ; logs/设置缓存）本身三面零覆盖——卸载 RMDir /r
  ; 连带删模组档案、profiles、缓存与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\Vortex"
  ${OrIf} ${DIR} == "$R3\r2modmanPlus-local"
  ${OrIf} ${DIR} == "$R3\Thunderstore Mod Manager"
  ${OrIf} ${DIR} == "$R3\CurseForge"
    StrCpy $R0 1
  ${EndIf}
  ; 漫画阅读与管理工具数据根精确同拒（第二百四十四批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\YACReader（书库设置/阅读数据）、
  ; $R3\cYo\ComicRack（书库数据库/脚本/设置）、
  ; $R3\cYo\ComicRack Community Edition（书库
  ; 数据库/脚本/设置）与 $R3\OpenComic（书库/书签/
  ; 设置）本身三面零覆盖——卸载 RMDir /r 连带删书库
  ; 数据、脚本、书签与设置，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R4\YACReader"
  ${OrIf} ${DIR} == "$R3\cYo\ComicRack"
  ${OrIf} ${DIR} == "$R3\cYo\ComicRack Community Edition"
  ${OrIf} ${DIR} == "$R3\OpenComic"
    StrCpy $R0 1
  ${EndIf}
  ; 电子书阅读与编辑工具数据根精确同拒（第二百四十五批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\sigil-ebook\sigil（偏好/词典/模板/工作区）、
  ; $R3\EDRLab.ThoriumReader（导入出版物/书库数据库/
  ; 书签/批注）、$R3\koodo-reader（书库图书/封面/配置
  ; 数据库/笔记/进度）与 $R4\Kobo\Kobo Desktop Edition
  ; （同步 kepub 图书/Kobo.sqlite）本身三面零覆盖——
  ; 卸载 RMDir /r 连带删偏好、出版物、书库数据、笔记
  ; 与设置，再无恢复。精确相等即拒；专用子目录照常
  ; 放行。环境根空串不误拒。
  ${If} ${DIR} == "$R4\sigil-ebook\sigil"
  ${OrIf} ${DIR} == "$R3\EDRLab.ThoriumReader"
  ${OrIf} ${DIR} == "$R3\koodo-reader"
  ${OrIf} ${DIR} == "$R4\Kobo\Kobo Desktop Edition"
    StrCpy $R0 1
  ${EndIf}
  ; 食谱管理软件数据根精确同拒（第二百四十六批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\Paprika Recipe Manager 3（食谱数据库/照片/
  ; 餐单/购物清单）、$R4\DVO\Cook'n（食谱数据库
  ; 工作区/食谱集/设置）、$R4\Radium Technologies\
  ; Living Cookbook（食谱数据库/食材/设置）与
  ; $R7\MasterCook 20（MC World 数据/食谱集/收藏
  ; 状态）本身三面零覆盖——卸载 RMDir /r 连带删
  ; 食谱、数据库、餐单与设置，再无恢复。精确相等
  ; 即拒；专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R4\Paprika Recipe Manager 3"
  ${OrIf} ${DIR} == "$R4\DVO\Cook'n"
  ${OrIf} ${DIR} == "$R4\Radium Technologies\Living Cookbook"
  ${OrIf} ${DIR} == "$R7\MasterCook 20"
    StrCpy $R0 1
  ${EndIf}
  ; 刺绣制版软件数据根精确同拒（第二百四十七批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R7\Wilcom\Hatch Embroidery（自定义字体/资产/
  ; 版本状态）、$R7\Wilcom\EmbroideryStudio（设计
  ; 模板/自定义资产）、$R7\BERNINA\BERNINA Embroidery
  ; （边框/字体/纹样/印章/模板/默认设置）与
  ; $R3\EMBIRD64（用户数据/插件/设置）本身三面零
  ; 覆盖——卸载 RMDir /r 连带删刺绣资产、模板、字体
  ; 与设置，再无恢复。精确相等即拒；专用子目录照常
  ; 放行。环境根空串不误拒。
  ${If} ${DIR} == "$R7\Wilcom\Hatch Embroidery"
  ${OrIf} ${DIR} == "$R7\Wilcom\EmbroideryStudio"
  ${OrIf} ${DIR} == "$R7\BERNINA\BERNINA Embroidery"
  ${OrIf} ${DIR} == "$R3\EMBIRD64"
    StrCpy $R0 1
  ${EndIf}
  ; 家装设计软件数据根精确同拒（第二百四十八批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\eTeks\Sweet Home 3D（偏好/导入家具/纹理/
  ; 插件/恢复）、$R3\Chief Architect Inc（程序
  ; 偏好）、$R3\IMSI Design（FloorPlan 用户数据/
  ; 设置）与 $R7\IMSI Design（共享 FloorPlan 数据）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删家装资产、
  ; 库、模板与设置，再无恢复。精确相等即拒；专用
  ; 子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\eTeks\Sweet Home 3D"
  ${OrIf} ${DIR} == "$R3\Chief Architect Inc"
  ${OrIf} ${DIR} == "$R3\IMSI Design"
  ${OrIf} ${DIR} == "$R7\IMSI Design"
    StrCpy $R0 1
  ${EndIf}
  ; 刻字裁切机软件数据根精确同拒（第二百四十九批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\com.aspexsoftware.Silhouette_Studio（偏好/
  ; 自定义材料设置）、$R7\com.aspexsoftware.
  ; Silhouette_Studio.8（本地设计库）、$R3\SignCut
  ; （Pro 1 裁切机设置）与 $R3\SignCut 2（Pro 2
  ; 裁切机设置）本身三面零覆盖——卸载 RMDir /r 连带
  ; 删设计库、自定义材料、偏好与裁切机设置，再无
  ; 恢复。精确相等即拒；专用子目录照常放行。环境根
  ; 空串不误拒。
  ${If} ${DIR} == "$R3\com.aspexsoftware.Silhouette_Studio"
  ${OrIf} ${DIR} == "$R7\com.aspexsoftware.Silhouette_Studio.8"
  ${OrIf} ${DIR} == "$R3\SignCut"
  ${OrIf} ${DIR} == "$R3\SignCut 2"
    StrCpy $R0 1
  ${EndIf}
  ; 积木建模软件数据根精确同拒（第二百五十批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\Stud.io（自定义零件/装饰/调色板）、
  ; $R4\Stud.io Backup（自定义零件与调色板备份）、
  ; $R3\LDCad（配置/零件箱/脚本）与
  ; $R4\LPub3D Software\LPub3D（配置/零件库/渲染
  ; 设置）本身三面零覆盖——卸载 RMDir /r 连带删自
  ; 定义零件、装饰、调色板、配置、脚本、零件库与
  ; 渲染设置，再无恢复。精确相等即拒；专用子目录
  ; 照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R4\Stud.io"
  ${OrIf} ${DIR} == "$R4\Stud.io Backup"
  ${OrIf} ${DIR} == "$R3\LDCad"
  ${OrIf} ${DIR} == "$R4\LPub3D Software\LPub3D"
    StrCpy $R0 1
  ${EndIf}
  ; 剧本与长篇写作软件数据根精确同拒（第二百五十一批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Final Draft（数据/语言文件/剧本备份）、
  ; $R3\Fade In（词典/模板/自动保存备份/快捷键
  ; 映射）、$R4\LiteratureAndLatte\Scrivener
  ; （项目模板/布局/编译设置/剧本格式/个人词表/主题/
  ; 自动备份）与 $R4\Movie Magic Screenwriter
  ; （设置）本身三面零覆盖——卸载 RMDir /r 连带删剧
  ; 本备份、模板、布局、编译与剧本格式设置、词典、
  ; 词表、主题与设置，再无恢复。精确相等即拒；专用
  ; 子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\Final Draft"
  ${OrIf} ${DIR} == "$R3\Fade In"
  ${OrIf} ${DIR} == "$R4\LiteratureAndLatte\Scrivener"
  ${OrIf} ${DIR} == "$R4\Movie Magic Screenwriter"
    StrCpy $R0 1
  ${EndIf}
  ; 直播制作软件数据根精确同拒（第二百五十二批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\slobs-client（Streamlabs Desktop 用户数据/
  ; 场景集合/设置/缓存）、$R7\XSplit\Broadcaster
  ; （演示文稿备份/崩溃转储）、$R3\Wirecast（偏好
  ; 设置）与 $R3\ManyCam（设置/日志）本身三面零
  ; 覆盖——卸载 RMDir /r 连带删场景集合、演示文稿
  ; 备份、偏好设置、设置、日志与缓存，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。环境根空串
  ; 不误拒。
  ${If} ${DIR} == "$R3\slobs-client"
  ${OrIf} ${DIR} == "$R7\XSplit\Broadcaster"
  ${OrIf} ${DIR} == "$R3\Wirecast"
  ${OrIf} ${DIR} == "$R3\ManyCam"
    StrCpy $R0 1
  ${EndIf}
  ; 屏幕录制软件数据根精确同拒（第二百五十三批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\TechSmith\Camtasia（Camtasia 授权与应用
  ; 数据）、$R3\Loom（日志/设置）、$R3\Blueberry
  ; （FlashBack 录制设置）与 $R4\Movavi\Screen
  ; Recorder（缓存/应用数据）本身三面零覆盖——卸载
  ; RMDir /r 连带删授权与应用数据、日志、设置与
  ; 缓存，再无恢复。精确相等即拒；专用子目录照常
  ; 放行。环境根空串不误拒。
  ${If} ${DIR} == "$R4\TechSmith\Camtasia"
  ${OrIf} ${DIR} == "$R3\Loom"
  ${OrIf} ${DIR} == "$R3\Blueberry"
  ${OrIf} ${DIR} == "$R4\Movavi\Screen Recorder"
    StrCpy $R0 1
  ${EndIf}
  ; 词典翻译软件数据根精确同拒（第二百五十四批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\GoldenDict（GoldenDict 配置与索引）、
  ; $R3\DeepL Voice（设置、会议转写与日志）、
  ; $R4\Yodao\DeskDict（有道词典设置、生词本与
  ; 离线词库）与 $R4\Francochinois\eudic（欧路
  ; 词典本地词典、学习数据与缓存）本身三面零覆盖——
  ; 卸载 RMDir /r 连带删配置、转写、生词本、词库与
  ; 学习数据，再无恢复。精确相等即拒；专用子目录照常
  ; 放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\GoldenDict"
  ${OrIf} ${DIR} == "$R3\DeepL Voice"
  ${OrIf} ${DIR} == "$R4\Yodao\DeskDict"
  ${OrIf} ${DIR} == "$R4\Francochinois\eudic"
    StrCpy $R0 1
  ${EndIf}
  ; 统计分析软件数据根精确同拒（第二百五十五批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\RStudio（RStudio 内部状态、打开文档、未保存
  ; 源文件与日志）、$R3\IBM\SPSS Statistics（SPSS
  ; Statistics 用户偏好与已装扩展）、$R4\OriginLab
  ; （Origin 已装应用、模板与定制数据）与
  ; $R3\GraphPad Software\Prism（Prism 偏好、配色
  ; 方案、自定义方程与日志）本身三面零覆盖——卸载
  ; RMDir /r 连带删状态、未保存源文件、偏好、扩展、
  ; 应用、模板、方程与日志，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R4\RStudio"
  ${OrIf} ${DIR} == "$R3\IBM\SPSS Statistics"
  ${OrIf} ${DIR} == "$R4\OriginLab"
  ${OrIf} ${DIR} == "$R3\GraphPad Software\Prism"
    StrCpy $R0 1
  ${EndIf}
  ; 模拟赛车伴随工具数据根精确同拒（第二百五十六批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\SimHubWpf（SimHub 设置、许可证激活与启动
  ; 偏好）、$R4\Britton_IT_Ltd（CrewChief 配置文件
  ; 与全部设置）、$R4\Racelabapps（RaceLab 本地
  ; 安装与设置数据）与 $R3\Kapps（Kapps 设置，官方
  ; FAQ 指明备份此夹）本身三面零覆盖——卸载
  ; RMDir /r 连带删设置、许可证激活、配置、布局与
  ; 叠加层偏好，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R4\SimHubWpf"
  ${OrIf} ${DIR} == "$R4\Britton_IT_Ltd"
  ${OrIf} ${DIR} == "$R4\Racelabapps"
  ${OrIf} ${DIR} == "$R3\Kapps"
    StrCpy $R0 1
  ${EndIf}
  ; 软件定义无线电接收与解码工具数据根精确同拒（第二百五十七批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\SDR-RADIO.com (V3)（SDR Console 收藏、滤波器
  ; 定义与卫星 TLE 缓存）、$R3\f4exb\SDRangel
  ; （SDRangel 配置与航空数据库等下载数据）、
  ; $R3\SDRplay（SDRuno 设置 ini 与日志）与
  ; $R3\UniTrunker（UniTrunker.xml 电台系统数据与
  ; Configure.xml 接收机配置）本身三面零覆盖——卸载
  ; RMDir /r 连带删收藏、滤波器定义、配置、设置与
  ; 电台系统数据，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\SDR-RADIO.com (V3)"
  ${OrIf} ${DIR} == "$R3\f4exb\SDRangel"
  ${OrIf} ${DIR} == "$R3\SDRplay"
  ${OrIf} ${DIR} == "$R3\UniTrunker"
    StrCpy $R0 1
  ${EndIf}
  ; 像素画与精灵图编辑工具数据根精确同拒（第二百五十八批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Aseprite（aseprite.ini 偏好、自定义画笔、
  ; 快捷键与 sessions 恢复备份）、$R4\Piskel
  ; （User Data 本地数据与缓存）、$R3\PyxelEdit
  ; （local store settings 快捷键与日志）与
  ; $R3\Pixelorama（config.ini 设置、logs 与
  ; layouts）本身三面零覆盖——卸载 RMDir /r 连带删
  ; 偏好、画笔、快捷键、恢复备份、设置与布局，
  ; 再无恢复。精确相等即拒；
  ; 专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\Aseprite"
  ${OrIf} ${DIR} == "$R4\Piskel"
  ${OrIf} ${DIR} == "$R3\PyxelEdit"
  ${OrIf} ${DIR} == "$R3\Pixelorama"
    StrCpy $R0 1
  ${EndIf}
  ; 扫描与OCR工具数据根精确同拒（第二百五十九批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\ABBYY（FineReader 设置与用户词典）、
  ; $R3\NAPS2（profiles.xml/config.xml 扫描
  ; 配置档与 OCR 组件）、$R3\LaserSoft Imaging
  ; （SilverFast 偏好与 NegaFix 配置档）与
  ; $R3\ScanSoft\OmniPage18（OmniPage 分区/
  ; 增强模板、训练文件、用户词典与工作流）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删设置、
  ; 配置档、模板、词典与工作流，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\ABBYY"
  ${OrIf} ${DIR} == "$R3\NAPS2"
  ${OrIf} ${DIR} == "$R3\LaserSoft Imaging"
  ${OrIf} ${DIR} == "$R3\ScanSoft\OmniPage18"
    StrCpy $R0 1
  ${EndIf}
  ; 桌面壁纸与桌面小部件工具数据根精确同拒（第二百六十批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Rainmeter（Rainmeter.ini 设置、布局与
  ; 插件）、$R4\Lively Wallpaper（壁纸与设置）、
  ; $R4\DisplayFusion（壁纸历史、日志与生成壁纸
  ; 文件）与 $R3\Stardock\Fences（布局快照、
  ; 备份与排障日志）本身三面零覆盖——卸载
  ; RMDir /r 连带删设置、布局、壁纸、历史、快照
  ; 与备份，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\Rainmeter"
  ${OrIf} ${DIR} == "$R4\Lively Wallpaper"
  ${OrIf} ${DIR} == "$R4\DisplayFusion"
  ${OrIf} ${DIR} == "$R3\Stardock\Fences"
    StrCpy $R0 1
  ${EndIf}
  ; BIM建筑信息模型工具数据根精确同拒（第二百六十一批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Autodesk\Revit（各版本 Revit.ini、快捷键
  ; 与插件）、$R3\Graphisoft（Archicad 偏好、工作
  ; 环境与 Teamwork 缓存）、$R3\Nemetschek\
  ; Vectorworks（各版本库、插件、设置与工作区）与
  ; $R4\Trimble\Tekla Structures（各版本 user.ini、
  ; 选项与功能区定制）本身三面零覆盖——卸载
  ; RMDir /r 连带删设置、快捷键、插件、偏好、工作
  ; 环境、库、工作区与定制，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\Autodesk\Revit"
  ${OrIf} ${DIR} == "$R3\Graphisoft"
  ${OrIf} ${DIR} == "$R3\Nemetschek\Vectorworks"
  ${OrIf} ${DIR} == "$R4\Trimble\Tekla Structures"
    StrCpy $R0 1
  ${EndIf}
  ; UI原型设计工具数据根精确同拒（第二百六十二批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Figma（桌面版 Desktop/DesktopProfile
  ; 缓存与会话）、$R4\Axure（本地设置与各版本
  ; 自动保存项目备份）、$R3\Balsamiq\
  ; Balsamiq Wireframes（Support Folder 项目
  ; 备份 LocalFiles/UnsavedFiles）与
  ; $R4\Justinmind（Default 日志与工作区配置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删缓存、
  ; 会话、设置、自动保存备份、项目备份与工作区
  ; 配置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\Figma"
  ${OrIf} ${DIR} == "$R4\Axure"
  ${OrIf} ${DIR} == "$R3\Balsamiq\Balsamiq Wireframes"
  ${OrIf} ${DIR} == "$R4\Justinmind"
    StrCpy $R0 1
  ${EndIf}
  ; 服装制版与3D试衣工具数据根精确同拒（第二百六十三批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\CLO（CLO/Marvelous Designer 应用
  ; 数据）、$R4\Browzwear\VStitcher
  ; （VStitcher 插件与日志）、
  ; $R3\Seamly2DTeam（Seamly2D 设置 ini）
  ; 与 $R4\Seamly2D（Seamly2D 运行日志）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; 应用数据、插件、日志与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R4\CLO"
  ${OrIf} ${DIR} == "$R4\Browzwear\VStitcher"
  ${OrIf} ${DIR} == "$R3\Seamly2DTeam"
  ${OrIf} ${DIR} == "$R4\Seamly2D"
    StrCpy $R0 1
  ${EndIf}
  ; 航海导航软件数据根精确同拒（第二百六十四批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R7\opencpn（OpenCPN 配置、航点/航线/航迹
  ; 与日志）、$R4\Rose Point Navigation Systems
  ; （Coastal Explorer 数据文件夹）、
  ; $R7\TimeZero（TimeZero 偏好与记录数据）
  ; 与 $R7\Expedition（Expedition 日志/归档/
  ; 配置与 marks 数据库）本身三面零覆盖——卸载
  ; RMDir /r 连带删配置、航点、航线、航迹、
  ; 偏好、日志与数据库，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R7\opencpn"
  ${OrIf} ${DIR} == "$R4\Rose Point Navigation Systems"
  ${OrIf} ${DIR} == "$R7\TimeZero"
  ${OrIf} ${DIR} == "$R7\Expedition"
    StrCpy $R0 1
  ${EndIf}
  ; 语言学田野调查工具数据根精确同拒（第二百六十五批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Praat（Praat 偏好、按钮文件与插件）、
  ; $R7\SIL\FieldWorks（FLEx 项目文件夹与
  ; Linked Files）、$R4\SayMore（SayMore.settings
  ; 设置）与 $R4\SIL\Bloom（Bloom ReaderTools
  ; 设置、Collections 与 localizations）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删偏好、
  ; 项目、设置与收藏集，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\Praat"
  ${OrIf} ${DIR} == "$R7\SIL\FieldWorks"
  ${OrIf} ${DIR} == "$R4\SayMore"
  ${OrIf} ${DIR} == "$R4\SIL\Bloom"
    StrCpy $R0 1
  ${EndIf}
  ; 圣经研读工具数据根精确同拒（第二百六十六批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\Logos（Logos 程序、Data 资源库与索引）、
  ; $R4\Verbum（Verbum 程序、Data 资源库与索引）、
  ; $R4\Accordance（Accordance Preferences 偏好
  ; 与设置）与 $R3\The Word（theWord 用户模块与
  ; config 配置）本身三面零覆盖——卸载 RMDir /r
  ; 连带删资源库、偏好与用户模块，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R4\Logos"
  ${OrIf} ${DIR} == "$R4\Verbum"
  ${OrIf} ${DIR} == "$R4\Accordance"
  ${OrIf} ${DIR} == "$R3\The Word"
    StrCpy $R0 1
  ${EndIf}
  ; 2D动画与漫画绘画工具数据根精确同拒（第二百六十七批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Toon Boom Animation（Harmony 偏好与设置）、
  ; $R3\CELSYSUserData（Clip Studio Paint 用户
  ; 数据、素材与设置）、$R3\Pencil2D（预设与
  ; 笔刷）与 $R4\FireAlpaca（配置、笔刷与预设）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删偏好、
  ; 素材、预设与笔刷，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\Toon Boom Animation"
  ${OrIf} ${DIR} == "$R3\CELSYSUserData"
  ${OrIf} ${DIR} == "$R3\Pencil2D"
  ${OrIf} ${DIR} == "$R4\FireAlpaca"
    StrCpy $R0 1
  ${EndIf}
  ; 数学与数值计算软件数据根精确同拒（第二百六十八批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Mathematica（Wolfram 用户基目录：偏好、
  ; 初始化与应用包）、$R3\MathWorks（MATLAB 设置、
  ; 布局与命令历史）、$R3\Scilab（SCIHOME 偏好与
  ; 历史）与 $R3\octave（GNU Octave GUI 设置与历史）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删偏好、
  ; 应用包、设置与历史，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\Mathematica"
  ${OrIf} ${DIR} == "$R3\MathWorks"
  ${OrIf} ${DIR} == "$R3\Scilab"
  ${OrIf} ${DIR} == "$R3\octave"
    StrCpy $R0 1
  ${EndIf}
  ; 乐谱制版软件数据根精确同拒（第二百六十九批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\MakeMusic（Finale 偏好、模板与配置）、
  ; $R3\Avid\Sibelius（Sibelius 谱面样式、稿纸、
  ; 播放配置与偏好）、$R3\tuxguitar（TuxGuitar
  ; 配置、历史、调弦与模板）与
  ; $R3\Steinberg\Dorico 6（Dorico 用户配置）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删偏好、模板、
  ; 样式、配置与历史，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\MakeMusic"
  ${OrIf} ${DIR} == "$R3\Avid\Sibelius"
  ${OrIf} ${DIR} == "$R3\tuxguitar"
  ${OrIf} ${DIR} == "$R3\Steinberg\Dorico 6"
    StrCpy $R0 1
  ${EndIf}
  ; 自酿与酒窖管理软件数据根精确同拒（第二百七十批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\BeerSmith3（BeerSmith 配方、设备档案、
  ; 原料与自动备份）、$R3\BeerTools Pro
  ; （BeerTools Pro Library.rsd 自定义原料、设备、
  ; 库存、水质档案与风格）、$R3\brewtarget
  ; （Brewtarget database.sqlite 配方与选项）与
  ; $R3\winelib（WineLib 酒窖、品酒日志与数据库）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删配方、
  ; 档案、原料、库数据与酒窖记录，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\BeerSmith3"
  ${OrIf} ${DIR} == "$R3\BeerTools Pro"
  ${OrIf} ${DIR} == "$R3\brewtarget"
  ${OrIf} ${DIR} == "$R3\winelib"
    StrCpy $R0 1
  ${EndIf}
  ; 交通仿真与行人疏散软件数据根精确同拒（第二百七十一批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Aimsun\Aimsun Next（Aimsun Next 表格视图
  ; 配置与日志）、$R3\PTV Vision\PTV Vissim 2026
  ; （Vissim defaults.inpx 与 defaults.layx 默认值）、
  ; $R3\PTV Vision\PTV Visum 2023（Visum
  ; licenses.data 许可缓存与用户数据）与
  ; $R3\Pathfinder（Pathfinder.props 用户偏好）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删仿真设置、
  ; 默认值、许可缓存与偏好，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\Aimsun\Aimsun Next"
  ${OrIf} ${DIR} == "$R3\PTV Vision\PTV Vissim 2026"
  ${OrIf} ${DIR} == "$R3\PTV Vision\PTV Visum 2023"
  ${OrIf} ${DIR} == "$R3\Pathfinder"
    StrCpy $R0 1
  ${EndIf}
  ; 摄影测量与实景三维重建软件数据根精确同拒（第二百七十二批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\Agisoft\Metashape Pro（Metashape Pro
  ; 用户脚本与设置）、$R4\pix4d（PIX4Dmapper
  ; 用户数据与许可状态）、$R3\DJI Terra（DJI
  ; Terra 重建缓存与日志）与
  ; $R4\Autodesk\Autodesk ReCap（ReCap 用户
  ; 数据、缓存与导入临时文件）本身三面零覆盖——
  ; 卸载 RMDir /r 连带删脚本、设置、许可状态、
  ; 缓存与日志，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R4\Agisoft\Metashape Pro"
  ${OrIf} ${DIR} == "$R4\pix4d"
  ${OrIf} ${DIR} == "$R3\DJI Terra"
  ${OrIf} ${DIR} == "$R4\Autodesk\Autodesk ReCap"
    StrCpy $R0 1
  ${EndIf}
  ; 测绘与大地测量数据处理软件数据根精确同拒（第二百七十三批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Trimble\Trimble Business Center（TBC
  ; 配置、项目模板与 User.options）、
  ; $R3\Carlson Software（Carlson Survey 支持与
  ; 用户文件）、$R3\MicroSurvey\MSCAD
  ; （MicroSurvey CAD 工作区与系统设置）与
  ; $R3\Blue Marble Geographics\Geographic
  ; Calculator x64（单用户工作区、设置与自定义
  ; 大地测量数据源）本身三面零覆盖——卸载 RMDir /r
  ; 连带删配置、模板、符号库、工作区设置与自定义
  ; 坐标系数据，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\Trimble\Trimble Business Center"
  ${OrIf} ${DIR} == "$R3\Carlson Software"
  ${OrIf} ${DIR} == "$R3\MicroSurvey\MSCAD"
  ${OrIf} ${DIR} == "$R3\Blue Marble Geographics\Geographic Calculator x64"
    StrCpy $R0 1
  ${EndIf}
  ; 显示器色彩校准与ICC特性文件软件数据根精确同拒（第二百七十四批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\DisplayCAL（配置、storage 与 logs）、
  ; $R4\Datacolor（Spyder Common 设置）、
  ; $R4\Calibrite\calibrite PROFILER
  ; （profiles 与 presets）与 $R7\X-Rite\i1Profiler
  ; （ColorSpaceRGB 工作流与测量参考）本身三面零覆盖
  ; ——卸载 RMDir /r 连带删校准设置、ICC 特性文件、
  ; 预设与测量工作流，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\DisplayCAL"
  ${OrIf} ${DIR} == "$R4\Datacolor"
  ${OrIf} ${DIR} == "$R4\Calibrite\calibrite PROFILER"
  ${OrIf} ${DIR} == "$R7\X-Rite\i1Profiler"
    StrCpy $R0 1
  ${EndIf}
  ; 文本扩展与片段管理软件数据根精确同拒（第二百七十五批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\PhraseExpress（phrases.pexdb 片段库与
  ; config.xml）、$R3\espanso（config 与 match YAML）、
  ; $R3\Beeftext（comboList.json 片段库）与
  ; $R7\PhraseExpress（全用户默认 config.xml）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删片段库、触发词与扩展
  ; 设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\PhraseExpress"
  ${OrIf} ${DIR} == "$R3\espanso"
  ${OrIf} ${DIR} == "$R3\Beeftext"
  ${OrIf} ${DIR} == "$R7\PhraseExpress"
    StrCpy $R0 1
  ${EndIf}
  ; 游戏开发引擎与编辑器软件数据根精确同拒（第二百七十六批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Godot（编辑器数据与设置、导出模板与
  ; app_userdata）、$R3\Unity（Asset Store 下载包）、
  ; $R3\GameMakerStudio2（用户设置与偏好）与
  ; $R7\GameMakerStudio2（系统设置、运行时与构建工具）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删编辑器设置、
  ; 导出模板、下载资产包、偏好与运行时，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\Godot"
  ${OrIf} ${DIR} == "$R3\Unity"
  ${OrIf} ${DIR} == "$R3\GameMakerStudio2"
  ${OrIf} ${DIR} == "$R7\GameMakerStudio2"
    StrCpy $R0 1
  ${EndIf}
  ; LaTeX 排版工具软件数据根精确同拒（第二百七十七批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\MiKTeX（用户配置与安装树）、
  ; $R4\MiKTeX（用户数据树）、
  ; $R3\texstudio（编辑器设置、会话与补全数据）与
  ; $R3\TUG\TeXworks（资源目录：补全、配置、词典
  ; 与模板）本身三面零覆盖——卸载 RMDir /r 连带删
  ; TeX 配置、已装宏包、编辑器设置与模板，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\MiKTeX"
  ${OrIf} ${DIR} == "$R4\MiKTeX"
  ${OrIf} ${DIR} == "$R3\texstudio"
  ${OrIf} ${DIR} == "$R3\TUG\TeXworks"
    StrCpy $R0 1
  ${EndIf}
  ; 磁盘空间分析工具软件数据根精确同拒（第二百七十八批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\WizTree3（WizTree 设置文件）、
  ; $R3\JAM Software\TreeSize（扫描历史）、
  ; $R3\JAM Software\TreeSize Professional
  ; （XML 配置文件）与
  ; $R3\JAM Software\TreeSize Free（设置）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删分析器设置、
  ; 扫描历史与配置文件，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\WizTree3"
  ${OrIf} ${DIR} == "$R3\JAM Software\TreeSize"
  ${OrIf} ${DIR} == "$R3\JAM Software\TreeSize Professional"
  ${OrIf} ${DIR} == "$R3\JAM Software\TreeSize Free"
    StrCpy $R0 1
  ${EndIf}
  ; 卡拉OK软件数据根精确同拒（第二百七十九批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Doblon\Siglos Karaoke Professional
  ; （设置痕迹）、
  ; $R4\Doblon\Siglos Karaoke Professional
  ; （siglos.db 歌曲库）、
  ; $R3\Doblon\Siglos Karaoke Player
  ; （Visualizations 可视化插件）与
  ; $R3\Doblon\Karaoke Video Creator
  ; （Backgrounds 背景）本身三面零覆盖——
  ; 卸载 RMDir /r 连带删歌曲库、设置、插件与
  ; 背景，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\Doblon\Siglos Karaoke Professional"
  ${OrIf} ${DIR} == "$R4\Doblon\Siglos Karaoke Professional"
  ${OrIf} ${DIR} == "$R3\Doblon\Siglos Karaoke Player"
  ${OrIf} ${DIR} == "$R3\Doblon\Karaoke Video Creator"
    StrCpy $R0 1
  ${EndIf}
  ; 占星软件数据根精确同拒（第二百八十批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Astrolabe\SolarFireX
  ; （漫游星盘档案）、
  ; $R4\Astrolabe\SolarFireX
  ; （本地星盘档案）、
  ; $R4\TimePassages
  ; （日志与崩溃转储）与
  ; $R4\HorosaDesktop
  ; （桌面运行时数据）本身三面零覆盖——
  ; 卸载 RMDir /r 连带删星盘档案、设置、日志与
  ; 运行时数据，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\Astrolabe\SolarFireX"
  ${OrIf} ${DIR} == "$R4\Astrolabe\SolarFireX"
  ${OrIf} ${DIR} == "$R4\TimePassages"
  ${OrIf} ${DIR} == "$R4\HorosaDesktop"
    StrCpy $R0 1
  ${EndIf}
  ; 天文馆星图软件数据根精确同拒（第二百八十一批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\Simulation Curriculum\Starry Night Prefs
  ; （Starry Night 7 Sky Data 覆写与偏好）、
  ; $R4\Simulation Curriculum\Starry Night 8 Prefs
  ; （Starry Night 8 Sky Data 覆写与偏好）、
  ; $R4\skychart
  ; （Cartes du Ciel 配置与数据库）与
  ; $R3\Knightware\Deep-Sky Planner 9
  ; （应用数据与轨道根数）本身三面零覆盖——
  ; 卸载 RMDir /r 连带删 Sky Data、偏好、配置、
  ; 数据库与观测数据，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R4\Simulation Curriculum\Starry Night Prefs"
  ${OrIf} ${DIR} == "$R4\Simulation Curriculum\Starry Night 8 Prefs"
  ${OrIf} ${DIR} == "$R4\skychart"
  ${OrIf} ${DIR} == "$R3\Knightware\Deep-Sky Planner 9"
    StrCpy $R0 1
  ${EndIf}
  ; 声学测量与房间校正软件数据根精确同拒（第二百八十二批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $PROFILE\REW（REW 诊断日志、测量临时副本与
  ; rewprefs.txt 偏好）、$DOCUMENTS\Smaart Suite
  ; （Smaart 配置与麦克风校正曲线）、
  ; $R4\Sonarworks\SoundID Reference（扬声器/耳机
  ; 校准档案、麦克风档案与 Systemwide 配置）与
  ; $R4\ARC Genesis（ARC Genesis 麦克风校准文件）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删测量
  ; 日志、配置、校准档案与校正数据，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$PROFILE\REW"
  ${OrIf} ${DIR} == "$DOCUMENTS\Smaart Suite"
  ${OrIf} ${DIR} == "$R4\Sonarworks\SoundID Reference"
  ${OrIf} ${DIR} == "$R4\ARC Genesis"
    StrCpy $R0 1
  ${EndIf}
  ; Git图形客户端软件数据根精确同拒（第二百八十三批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\.gitkraken（GitKraken Desktop profiles、
  ; 偏好与集成状态）、
  ; $R4\Atlassian\SourceTree（SourceTree 书签、
  ; 打开标签页、托管账号、自定义动作与日志）、
  ; $R3\GitHub Desktop（GitHub Desktop 用户数据
  ; 与日志）与 $R3\syntevo\SmartGit（SmartGit
  ; 各主版本设置目录、许可证与日志）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删 profiles、
  ; 偏好、书签、仓库列表、设置与日志，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\.gitkraken"
  ${OrIf} ${DIR} == "$R4\Atlassian\SourceTree"
  ${OrIf} ${DIR} == "$R3\GitHub Desktop"
  ${OrIf} ${DIR} == "$R3\syntevo\SmartGit"
    StrCpy $R0 1
  ${EndIf}
  ; 网络抓包与代理调试软件数据根精确同拒（第二百八十四批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R3\Wireshark（Wireshark 个人配置：profiles、
  ; 偏好、过滤器与插件）、$DOCUMENTS\Fiddler2
  ; （Fiddler Classic Captures 历史、Scripts 与
  ; Inspectors）、$R3\Charles（Charles
  ; charles.config）与 $PROFILE\.mitmproxy
  ; （mitmproxy config.yaml 与 CA 证书文件）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删 profiles、
  ; 抓包历史、脚本、配置与证书，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\Wireshark"
  ${OrIf} ${DIR} == "$DOCUMENTS\Fiddler2"
  ${OrIf} ${DIR} == "$R3\Charles"
  ${OrIf} ${DIR} == "$PROFILE\.mitmproxy"
    StrCpy $R0 1
  ${EndIf}
  ; 电路仿真软件数据根精确同拒（第二百八十五批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert 精确根集）：
  ; $R4\LTspice（LTspice 库、符号与示例）、
  ; $R7\National Instruments\Circuit Design Suite
  ; （Multisim 主元件数据库）、$R7\Labcenter
  ; Electronics\Proteus 9 Professional（Proteus 库、
  ; 示例与 MCAD 模型）与 $R3\SIMetrix Technologies\
  ; SIMetrix800（SIMetrix 用户器件目录与配置）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删库、符号、
  ; 元件数据库、模型与配置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R4\LTspice"
  ${OrIf} ${DIR} == "$R7\National Instruments\Circuit Design Suite"
  ${OrIf} ${DIR} == "$R7\Labcenter Electronics\Proteus 9 Professional"
  ${OrIf} ${DIR} == "$R3\SIMetrix Technologies\SIMetrix800"
    StrCpy $R0 1
  ${EndIf}
  ; 化学结构与分子建模软件数据根精确同拒
  ; （第二百八十六批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R4\OpenChemistry\Avogadro（Avogadro 用户
  ; 插件与数据）、$PROFILE\chemaxon
  ; （MarvinSketch 配置、模板与同源基团定义）、
  ; $R7\PerkinElmerInformatics（ChemDraw Items
  ; 偏好、模板、昵称与热键）与
  ; $R4\UCSF\ChimeraX（ChimeraX 偏好、历史与
  ; 用户束）本身三面零覆盖——卸载 RMDir /r 连带
  ; 删插件、模板、偏好、昵称与束，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R4\OpenChemistry\Avogadro"
  ${OrIf} ${DIR} == "$PROFILE\chemaxon"
  ${OrIf} ${DIR} == "$R7\PerkinElmerInformatics"
  ${OrIf} ${DIR} == "$R4\UCSF\ChimeraX"
    StrCpy $R0 1
  ${EndIf}
  ; 显微成像与生物图像分析软件数据根精确同拒
  ; （第二百八十七批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $PROFILE\.imagej（ImageJ/Fiji IJ_Prefs 偏好）、
  ; $R3\QuPath（QuPath 按版本扩展与用户数据）、
  ; $R4\napari（napari 按环境 settings.yaml 设置）
  ; 与 $R4\Micro-Manager（Micro-Manager 用户档案
  ; 与采集设置）本身三面零覆盖——卸载 RMDir /r
  ; 连带删偏好、扩展、设置与档案，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$PROFILE\.imagej"
  ${OrIf} ${DIR} == "$R3\QuPath"
  ${OrIf} ${DIR} == "$R4\napari"
  ${OrIf} ${DIR} == "$R4\Micro-Manager"
    StrCpy $R0 1
  ${EndIf}
  ; 遥感与地理空间影像处理软件数据根精确同拒
  ; （第二百八十八批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R3\SNAP（ESA SNAP Desktop 配置、偏好与
  ; 扩展模块）、$PROFILE\.idl（ENVI 偏好、扩展
  ; 与自定义代码）、$R4\GlobalMapper（Global
  ; Mapper 自定义设置、着色器与在线源）与
  ; $R3\ESRI\ArcGISPro（ArcGIS Pro 漫游收藏
  ; 与设置）本身三面零覆盖——卸载 RMDir /r
  ; 连带删配置、偏好、扩展与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\SNAP"
  ${OrIf} ${DIR} == "$PROFILE\.idl"
  ${OrIf} ${DIR} == "$R4\GlobalMapper"
  ${OrIf} ${DIR} == "$R3\ESRI\ArcGISPro"
    StrCpy $R0 1
  ${EndIf}
  ; 动作捕捉与运动分析软件数据根精确同拒
  ; （第二百八十九批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R3\Kinovea（Kinovea 偏好、插件与镜头
  ; 标定）、$R3\Vicon（Vicon Nexus 私有配置）、
  ; $R3\Qualisys（Qualisys QTM 项目预设）与
  ; $R7\OptiTrack\Motive（OptiTrack Motive
  ; 预设与设备配置）本身三面零覆盖——卸载
  ; RMDir /r 连带删偏好、配置、预设与设备
  ; 配置，再无恢复。精确相等即拒；专用
  ; 子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\Kinovea"
  ${OrIf} ${DIR} == "$R3\Vicon"
  ${OrIf} ${DIR} == "$R3\Qualisys"
  ${OrIf} ${DIR} == "$R7\OptiTrack\Motive"
    StrCpy $R0 1
  ${EndIf}
  ; 医学影像 DICOM 查看与分割软件数据根精确同拒
  ; （第二百九十批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R3\RadiAnt（RadiAnt DICOM 查看器设置与
  ; PACS 节点）、$R3\MicroDicom（MicroDicom
  ; 设置与影像缓存索引）、$R3\ITK-SNAP
  ; （ITK-SNAP 分割预设与工作区）与
  ; $R3\NA-MIC（3D Slicer 扩展与模块配置）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; 设置、节点、索引、预设与配置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\RadiAnt"
  ${OrIf} ${DIR} == "$R3\MicroDicom"
  ${OrIf} ${DIR} == "$R3\ITK-SNAP"
  ${OrIf} ${DIR} == "$R3\NA-MIC"
    StrCpy $R0 1
  ${EndIf}
  ; 水文与水动力模拟软件数据根精确同拒
  ; （第二百九十一批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R3\EPASWMM（EPA SWMM 个人设置）、
  ; $R3\DHI\MIKE+（MIKE+ 用户偏好与背景地图
  ; 缓存）、$R4\HEC（HEC-RAS Mapper 地图设置
  ; 与网络地图定义）与 $R3\Deltares（Deltares
  ; CoDeS/Delft3D 模型工作目录与设置）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删设置、
  ; 偏好、缓存与模型工作目录，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\EPASWMM"
  ${OrIf} ${DIR} == "$R3\DHI\MIKE+"
  ${OrIf} ${DIR} == "$R4\HEC"
  ${OrIf} ${DIR} == "$R3\Deltares"
    StrCpy $R0 1
  ${EndIf}
  ; 工业自动化 PLC 编程软件数据根精确同拒
  ; （第二百九十二批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R3\CODESYS（CODESYS IDE 设置、配置档案与
  ; 编辑器布局）、$R3\Siemens\Automation
  ; （TIA Portal 用户设置与用户 Add-In）、
  ; $R4\Rockwell Automation（Studio 5000 模板、
  ; 启动器与激活数据）与 $R3\Beckhoff（TwinCAT
  ; 库仓库与 EtherCAT 缓存）本身三面零覆盖——
  ; 卸载 RMDir /r 连带删设置、档案、库与激活
  ; 数据，再无恢复。精确相等即拒；专用子目录
  ; 照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\CODESYS"
  ${OrIf} ${DIR} == "$R3\Siemens\Automation"
  ${OrIf} ${DIR} == "$R4\Rockwell Automation"
  ${OrIf} ${DIR} == "$R3\Beckhoff"
    StrCpy $R0 1
  ${EndIf}
  ; CAE 工程仿真软件数据根精确同拒
  ; （第二百九十三批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R3\Ansys（Ansys 各版用户设置与 HPC 许可
  ; 偏好，官方 Licensing Guide A 级）、
  ; $PROFILE\.comsol（COMSOL 各版偏好目录与
  ; Model Manager 服务器设置/日志，官方文档
  ; A 级）、$R4\CD-adapco（Simcenter STAR-CCM+
  ; 各版用户设置与已存服务器配置，Siemens 官方
  ; 社区支持文 B 级）与 $R4\MSC\MSC_Apex
  ; （MSC Apex 配置，用户设置/调色板/日志指向，
  ; Cadence 厂商社区 B 级）本身三面零覆盖——
  ; 卸载 RMDir /r 连带删设置、偏好与配置，再无
  ; 恢复。精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\Ansys"
  ${OrIf} ${DIR} == "$PROFILE\.comsol"
  ${OrIf} ${DIR} == "$R4\CD-adapco"
  ${OrIf} ${DIR} == "$R4\MSC\MSC_Apex"
    StrCpy $R0 1
  ${EndIf}
  ; 结构工程分析设计软件数据根精确同拒
  ; （第二百九十四批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R4\Computers and Structures（ETABS/SAP2000
  ; 各版用户设置子目录，CSI 官方 ReadMe A 级）、
  ; $R4\Bentley\Engineering（STAAD.Pro 各版
  ; Default 界面定制/最近文件/截面映射，Bentley
  ; 官方 KB A 级）、$R4\Dlubal（RFEM 6/RSTAB 9
  ; 工作目录与 configs，Dlubal 官方 KB A 级）与
  ; $R4\SCIA（SCIAEngineer 各版 User.config
  ; 热键/布局，SCIA 官方 FAQ A 级）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删设置、定制与
  ; 配置，再无恢复。精确相等即拒；专用子目录
  ; 照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R4\Computers and Structures"
  ${OrIf} ${DIR} == "$R4\Bentley\Engineering"
  ${OrIf} ${DIR} == "$R4\Dlubal"
  ${OrIf} ${DIR} == "$R4\SCIA"
    StrCpy $R0 1
  ${EndIf}
  ; 机械CAD设计软件数据根精确同拒
  ; （第二百九十五批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R3\SOLIDWORKS（SOLIDWORKS 各版子目录
  ; 日志与应用数据，SOLIDWORKS 官方站 A 级）、
  ; $R3\PTC（Creo Parametric
  ; ProENGINEER\Wildfire\.wf\.Settings 界面
  ; 定制与 mapkeys，PTC 官方 Help A 级）、
  ; $R3\DassaultSystemes（CATIA/3DEXPERIENCE
  ; CATSettings 用户偏好与定制，Dassault 官方
  ; 社区 A 级）与 $R3\Bricsys（BricsCAD 各版
  ; RoamableRootFolder 定制/绘图样式/支持
  ; 文件，Bricsys 官方 Help A 级）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删设置、定制
  ; 与支持文件，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\SOLIDWORKS"
  ${OrIf} ${DIR} == "$R3\PTC"
  ${OrIf} ${DIR} == "$R3\DassaultSystemes"
  ${OrIf} ${DIR} == "$R3\Bricsys"
    StrCpy $R0 1
  ${EndIf}
  ; 3D动画与影视制作软件数据根精确同拒
  ; （第二百九十六批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R3\Maxon（Cinema 4D 各版偏好/布局/快捷键/
  ; 插件/userrepository 用户资产库，Maxon 官方
  ; support KB A 级）、$R4\Autodesk\3dsMax
  ; （3ds Max 各年/语言版用户数据与启动脚本，
  ; Autodesk 官方 Help A 级）、$R4\Reallusion
  ; （iClone/Character Creator 日志与
  ; RLDownloads 下载件，Reallusion 官方论坛
  ; A 级）与 $R3\Luxology（Modo 配置/Configs/
  ; Scripts，Foundry 官方 support A 级）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删设置、定制
  ; 与用户资产，再无恢复。精确相等即拒；专用
  ; 子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\Maxon"
  ${OrIf} ${DIR} == "$R4\Autodesk\3dsMax"
  ${OrIf} ${DIR} == "$R4\Reallusion"
  ${OrIf} ${DIR} == "$R3\Luxology"
    StrCpy $R0 1
  ${EndIf}
  ; 音频插件与混音软件数据根精确同拒
  ; （第二百九十七批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R3\FabFilter（Twin/Timeless/Saturn 等
  ; 各插件 Component Presets 分段预设，
  ; FabFilter 官方 help A 级）、
  ; $R3\Universal Audio（UAD 偏好与 Console
  ; Sessions 会话，Universal Audio 官方 help
  ; A 级）、$R3\Waves Audio（Waves 插件
  ; Preferences/Caches，Waves 官方 support
  ; A 级）与 $R3\Valhalla DSP, LLC
  ; （ValhallaRoom/ValhallaUberMod User
  ; Presets 用户预设，Valhalla DSP 官方
  ; support/FAQ A 级）本身三面零覆盖——卸载
  ; RMDir /r 连带删预设、会话与设置，再无
  ; 恢复。精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\FabFilter"
  ${OrIf} ${DIR} == "$R3\Universal Audio"
  ${OrIf} ${DIR} == "$R3\Waves Audio"
  ${OrIf} ${DIR} == "$R3\Valhalla DSP, LLC"
    StrCpy $R0 1
  ${EndIf}
  ; 母带效果与虚拟乐器软件数据根精确同拒
  ; （第二百九十八批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R3\IK Multimedia（TONEX 等各产品 Settings
  ; 设置与日志，IK Multimedia 官方
  ; forum/support A 级）、$R3\iZotope（Ozone
  ; Matching EQ 快照等各产品数据，iZotope 官方
  ; support A 级）、$R3\Softube（Console 1 User
  ; Presets 用户预设，Softube 官方 user manual
  ; A 级）与 $R3\MeldaProduction（各插件
  ; .presets 预设与设置/配置，MeldaProduction
  ; 官方 documentation A 级）本身三面零覆盖——
  ; 卸载 RMDir /r 连带删预设与设置，再无恢复。
  ; 精确相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R3\IK Multimedia"
  ${OrIf} ${DIR} == "$R3\iZotope"
  ${OrIf} ${DIR} == "$R3\Softube"
  ${OrIf} ${DIR} == "$R3\MeldaProduction"
    StrCpy $R0 1
  ${EndIf}
  ; DAW与虚拟乐器软件数据根精确同拒
  ; （第二百九十九批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R3\Cakewalk（SONAR 各版用户数据文件夹，
  ; Cakewalk 官方 knowledge base A 级）、
  ; $R3\Celemony Software GmbH（Melodyne
  ; preferences 偏好文件，Celemony 官方
  ; helpcenter A 级）、$R3\Spitfire Audio
  ; （Settings 设置与 spitfire.properties，
  ; Spitfire Audio 官方 support/手册 A 级）与
  ; $R7\Kilohearts（插件工厂内容与预设等必需
  ; 文件，Kilohearts 官方 docs A 级）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删用户数据、
  ; 偏好、设置与内容，再无恢复。精确相等即
  ; 拒；专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\Cakewalk"
  ${OrIf} ${DIR} == "$R3\Celemony Software GmbH"
  ${OrIf} ${DIR} == "$R3\Spitfire Audio"
  ${OrIf} ${DIR} == "$R7\Kilohearts"
    StrCpy $R0 1
  ${EndIf}
  ; 虚拟乐器与插件预设软件数据根精确同拒
  ; （第三百批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R7\Arturia（Presets 工厂/用户预设与
  ; db.db3 预设索引，Arturia 官方 support
  ; FAQ A 级）、$R7\Spectrasonics（STEAM/SAGE
  ; 音色库默认位置，Spectrasonics 官方
  ; knowledgebase A 级）、$R7\Slate Digital
  ; （各插件 Presets 预设文件，Slate Digital
  ; 官方 support A 级）与 $R3\Toontrack
  ; （EZdrummer/Superior3 的 MidiDB MIDI
  ; 数据库，Toontrack 官方 forum 技术顾问
  ; A 级）本身三面零覆盖——卸载 RMDir /r
  ; 连带删预设、音色库与 MIDI 数据库，再无
  ; 恢复。精确相等即拒；专用子目录照常
  ; 放行。环境根空串不误拒。
  ${If} ${DIR} == "$R7\Arturia"
  ${OrIf} ${DIR} == "$R7\Spectrasonics"
  ${OrIf} ${DIR} == "$R7\Slate Digital"
  ${OrIf} ${DIR} == "$R3\Toontrack"
    StrCpy $R0 1
  ${EndIf}
  ; 吉他与插件预设软件数据根精确同拒
  ; （第三百零一批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R7\Neural DSP（各插件 Preset Files
  ; 预设文件，Neural DSP 官方 user manual
  ; A 级）、$R3\Overloud（TH-U 应用数据
  ; 与预设库，Cakewalk 官方 help A 级）、
  ; $R7\UnfilteredAudio（Battalion 工厂
  ; 预设与 Sample Library 采样库，
  ; Unfiltered Audio 官方 FAQ A 级）与
  ; $R3\Two notes Audio Engineering
  ; （Torpedo 虚拟箱体 Cabinets，Two notes
  ; 官方 wiki manual A 级）本身三面零
  ; 覆盖——卸载 RMDir /r 连带删预设、
  ; 采样库与虚拟箱体，再无恢复。精确
  ; 相等即拒；专用子目录照常放行。
  ; 环境根空串不误拒。
  ${If} ${DIR} == "$R7\Neural DSP"
  ${OrIf} ${DIR} == "$R3\Overloud"
  ${OrIf} ${DIR} == "$R7\UnfilteredAudio"
  ${OrIf} ${DIR} == "$R3\Two notes Audio Engineering"
    StrCpy $R0 1
  ${EndIf}
  ; 音频插件预设软件数据根精确同拒
  ; （第三百零二批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R3\PositiveGrid（BIAS Amp2 设置文件，
  ; Positive Grid 官方 help A 级）、
  ; $R3\Wavesfactory（Equalizer 预设与手册，
  ; Wavesfactory 官方 user manual A 级）、
  ; $R3\UnitedPlugins（插件预设，
  ; UnitedPlugins 官方 documentation A 级）
  ; 与 $R3\Audiaire（Zenith 预设，Audiaire
  ; 官方 user manual A 级）本身三面零
  ; 覆盖——卸载 RMDir /r 连带删设置与
  ; 预设，再无恢复。精确相等即拒；专用
  ; 子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\PositiveGrid"
  ${OrIf} ${DIR} == "$R3\Wavesfactory"
  ${OrIf} ${DIR} == "$R3\UnitedPlugins"
  ${OrIf} ${DIR} == "$R3\Audiaire"
  ; 模块与插件预设软件数据根精确同拒
  ; （第三百零三批 C，同 ISS 两危险根判定、
  ; $R3\Kuassa（Amplifikation 设置文件，
  ; Kuassa 用户手册 A 级）、$R3\Voltage
  ; （Voltage Modular 模块预设，Cherry Audio
  ; 官方 docs A 级）、$R3\Cableguys
  ; （ShaperBox 预设，预设包指南 B 级）与
  ; $R3\Sound Particles（Space Controller
  ; 用户预设，用户手册 B 级）本身三面零
  ${OrIf} ${DIR} == "$R3\Kuassa"
  ${OrIf} ${DIR} == "$R3\Voltage"
  ${OrIf} ${DIR} == "$R3\Cableguys"
  ${OrIf} ${DIR} == "$R3\Sound Particles"
    StrCpy $R0 1
  ${EndIf}
  ; 母带插件预设软件数据根精确同拒
  ; （第三百零四批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R3\Voxengo（插件设置与预设文件，
  ; Voxengo 官方用户指南 A 级）、$R3\Klanghelm
  ; （DC8C3 用户预设，Klanghelm 官方手册
  ; A 级）、$R3\Acon Digital（处理器用户
  ; 预设，Acon Digital 官方指南 A 级）与
  ; $R3\Tokyo Dawn Labs（TDR SlickEQ M
  ; 配置文件，社区实测记录 B 级）本身三面
  ; 零覆盖——卸载 RMDir /r 连带删设置与
  ; 预设，再无恢复。精确相等即拒；专用
  ; 子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\Voxengo"
  ${OrIf} ${DIR} == "$R3\Klanghelm"
  ${OrIf} ${DIR} == "$R3\Acon Digital"
  ${OrIf} ${DIR} == "$R3\Tokyo Dawn Labs"
    StrCpy $R0 1
  ${EndIf}
  ; 音频插件预设与授权软件数据根精确同拒
  ; （第三百零五批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R3\Plugin Alliance（PA 授权文件夹，
  ; Plugin Alliance 官方支持 A 级）、
  ; $R3\D16 Group（Sigmund/LuSH-101 预设，
  ; D16 官方手册 A 级）、$R3\Sonarworks
  ; （SoundID VoiceAI 预设资产与设置，
  ; Sonarworks 官方支持 A 级；LOCALAPPDATA
  ; 子目录已拒不覆盖此根）与 $R3\H9 Control
  ; （H9 用户预设与预设列表，Eventide 官方
  ; 论坛记录 B 级）本身三面零覆盖——卸载
  ; RMDir /r 连带删授权、预设与设置，再无
  ; 恢复。精确相等即拒；专用子目录照常
  ; 放行。环境根空串不误拒。
  ${If} ${DIR} == "$R3\Plugin Alliance"
  ${OrIf} ${DIR} == "$R3\D16 Group"
  ${OrIf} ${DIR} == "$R3\Sonarworks"
  ${OrIf} ${DIR} == "$R3\H9 Control"
    StrCpy $R0 1
  ${EndIf}
  ; 音频插件用户预设软件数据根精确同拒
  ; （第三百零六批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R8\Documents\Soundtoys（Soundtoys 5
  ; 工厂/用户预设，Soundtoys 官方支持
  ; A 级）、$DOCUMENTS\UVI（Falcon User
  ; Presets 用户预设，UVI 官方手册 A 级）、
  ; $DOCUMENTS\Blue Cat Audio（各插件
  ; Presets 用户预设与 Skins，Blue Cat
  ; Audio 官方手册 A 级）与 $DOCUMENTS\
  ; PSPaudioware.com（User Presets 用户
  ; 预设，PSP 官方手册镜像记录 B 级）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删用户
  ; 预设与皮肤，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。环境根空串不误拒。
  ${If} ${DIR} == "$R8\Documents\Soundtoys"
  ${OrIf} ${DIR} == "$DOCUMENTS\UVI"
  ${OrIf} ${DIR} == "$DOCUMENTS\Blue Cat Audio"
  ${OrIf} ${DIR} == "$DOCUMENTS\PSPaudioware.com"
    StrCpy $R0 1
  ${EndIf}
  ; 音频插件预设与偏好软件数据根精确同拒
  ; （第三百零七批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R3\KORG（wavestate/modwave/multi-poly
  ; native 偏好文件，KORG 官方支持 A 级）、
  ; $R3\SynchroArts（Revoice Pro
  ; APT/Doubler 用户预设与会话模板，
  ; Synchro Arts 官方手册 A 级）、
  ; $R3\NUGEN Audio（Paragon 用户预设，
  ; NUGEN cookbook 记录 B 级）与
  ; $R3\Modartt（Pianoteq 用户预设与
  ; MIDI 映射，Modartt 官方论坛记录 B 级）
  ; 本身三面零覆盖——卸载 RMDir /r 连带删
  ; 用户预设、模板与偏好，再无恢复。精确
  ; 相等即拒；专用子目录照常放行。环境根
  ; 空串不误拒。
  ${If} ${DIR} == "$R3\KORG"
  ${OrIf} ${DIR} == "$R3\SynchroArts"
  ${OrIf} ${DIR} == "$R3\NUGEN Audio"
  ${OrIf} ${DIR} == "$R3\Modartt"
    StrCpy $R0 1
  ${EndIf}
  ; 音频插件厂商预设软件数据根精确同拒
  ; （第三百零八批 C，同 ISS 两危险根判定、
  ; zip PS1 两 Assert 精确根集）：
  ; $R3\Cytomic（The Glue/The Drop 预设与
  ; Settings 设置，卸载残留记录 B 级）、
  ; $R3\LiquidSonics（Seventh Heaven
  ; Professional User Presets 用户预设，
  ; 评测记录 B 级）、$DOCUMENTS\Sugar Bytes
  ; （各插件 Presets 工厂/用户预设，
  ; Sugar Bytes 官方手册 A 级）与
  ; $DOCUMENTS\Sonnox（Oxford 用户预设
  ; Presets，Sonnox 官方支持 A 级）本身
  ; 三面零覆盖——卸载 RMDir /r 连带删
  ; 用户预设与设置，再无恢复。精确相等
  ; 即拒；专用子目录照常放行。环境根
  ; 空串不误拒。
  ${If} ${DIR} == "$R3\Cytomic"
  ${OrIf} ${DIR} == "$R3\LiquidSonics"
  ${OrIf} ${DIR} == "$DOCUMENTS\Sugar Bytes"
  ${OrIf} ${DIR} == "$DOCUMENTS\Sonnox"
    StrCpy $R0 1
  ${EndIf}
  ; 模拟器用户数据根精确同拒（第三百零九批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$DOCUMENTS\iRacing
  ; （setups/replays/paints，iRacing 官方支持
  ; A 级）、$DOCUMENTS\Assetto Corsa、
  ; $DOCUMENTS\Automobilista 2 与
  ; $PROFILE\Saved Games\DCS 本身三面
  ; 零覆盖——卸载 RMDir /r 连带删用户调校
  ; 与设置，再无恢复。精确相等即拒；
  ; 专用子目录照常放行。
  ${If} ${DIR} == "$DOCUMENTS\iRacing"
  ${OrIf} ${DIR} == "$DOCUMENTS\Assetto Corsa"
  ${OrIf} ${DIR} == "$DOCUMENTS\Automobilista 2"
  ${OrIf} ${DIR} == "$PROFILE\Saved Games\DCS"
    StrCpy $R0 1
  ${EndIf}
  ; 影音创作用户数据根精确同拒（第三百一十批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$DOCUMENTS\Adobe\Premiere Pro
  ; （auto-save/previews）、$R3\Adobe\After
  ; Effects（settings）、$R3\Blackmagic
  ; Design\DaVinci Resolve（config/database）
  ; 与 $DOCUMENTS\Image-Line\FL Studio
  ; （projects/presets）本身三面零覆盖——
  ; 卸载 RMDir /r 连带删用户工程与设置，
  ; 再无恢复。精确相等即拒；专用子目录
  ; 照常放行。
  ${If} ${DIR} == "$DOCUMENTS\Adobe\Premiere Pro"
  ${OrIf} ${DIR} == "$R3\Adobe\After Effects"
  ${OrIf} ${DIR} == "$R3\Blackmagic Design\DaVinci Resolve"
  ${OrIf} ${DIR} == "$DOCUMENTS\Image-Line\FL Studio"
    StrCpy $R0 1
  ${EndIf}
  ; 游戏开发书库用户数据根精确同拒（第三百一十一批 C，
  ; 同 ISS 两危险根判定、zip PS1 两 Assert
  ; 精确根集）：$DOCUMENTS\Unreal Projects
  ; （projects）、$R4\UnrealEngine（derived
  ; data/config，$R4=LOCALAPPDATA）、
  ; $DOCUMENTS\Calibre Library（books/
  ; metadata）与 $R3\calibre（settings/
  ; plugins，$R3=APPDATA）本身三面零覆盖——
  ; 卸载 RMDir /r 连带删用户工程与书库，
  ; 再无恢复。精确相等即拒；专用子目录
  ; 照常放行。
  ${If} ${DIR} == "$DOCUMENTS\Unreal Projects"
  ${OrIf} ${DIR} == "$R4\UnrealEngine"
  ${OrIf} ${DIR} == "$DOCUMENTS\Calibre Library"
  ${OrIf} ${DIR} == "$R3\calibre"
    StrCpy $R0 1
  ${EndIf}
  ${If} $R0 == 1
    !if "${MSG}" != ""
      MessageBox MB_ICONSTOP "${MSG}"
      Abort
    !else
      Return
    !endif
  ${EndIf}
!macroend

!macro JarvisRejectDirExact DIR MSG
  ${If} $JarvisGuardDir == "${DIR}"
    MessageBox MB_ICONSTOP "${MSG}"
    Abort
  ${EndIf}
!macroend

!macro JarvisRejectDirUnder DIR MSG
  ; 拦截 DIR 本身及其子目录（下一字符须为 \ 或串尾，避免误伤同前缀兄弟目录）
  StrLen $R1 "${DIR}"
  StrCpy $R0 $JarvisGuardDir $R1
  ${If} $R0 == "${DIR}"
    StrCpy $R2 $JarvisGuardDir 1 $R1
    ${If} $R2 == ""
    ${OrIf} $R2 == "\"
      MessageBox MB_ICONSTOP "${MSG}"
      Abort
    ${EndIf}
  ${EndIf}
!macroend

!macro JarvisGuardInstDir MSG
  ; 程序目录危险根三面一致（第一百二十五批 C）：本宏与 zip PS1
  ; Assert-SafeInstallDir 同集，ISS 面此前向导目录页与
  ; PrepareToInstall 从无此拒绝（/DIR= 盘根/系统树/用户根/
  ; D:\JarvisData 树全放行、[InstallDelete] 整树清子目录、
  ; 登记后换面覆盖被本宏挡死），125C ISS 补
  ; IsDangerousProgramDir 同集判定，三面同口径。
  ; 在副本上校验，不改写 $INSTDIR 本身（目录页打字时 .onVerifyInstDir
  ; 会反复触发）。去掉尾部反斜杠（盘根 "D:\" 长度 3 不动），使精确
  ; 匹配不被尾斜杠绕过。
  StrCpy $JarvisGuardDir $INSTDIR
  StrLen $R1 $JarvisGuardDir
  ${If} $R1 > 3
    StrCpy $R2 $JarvisGuardDir 1 -1
    ${If} $R2 == "\"
      IntOp $R1 $R1 - 1
      StrCpy $JarvisGuardDir $JarvisGuardDir $R1
    ${EndIf}
  ${EndIf}
  ; 盘根/过短路径与非盘符路径（相对路径、UNC）一律拒绝
  StrLen $R1 $JarvisGuardDir
  ${If} $R1 <= 3
    MessageBox MB_ICONSTOP "${MSG}"
    Abort
  ${EndIf}
  StrCpy $R2 $JarvisGuardDir 1 1
  ${If} $R2 != ":"
    MessageBox MB_ICONSTOP "${MSG}"
    Abort
  ${EndIf}
  ; 相对/盘符相对路径三面一致（第一百二十六批 C，同 ISS 程序/
  ; 数据/备份判定与 zip PS1 两 Assert 查原始路径）：此前本宏只
  ; 查第二字符冒号，/D=D:Jarvis 盘符相对放行、按安装 cwd 解析
  ; 装成且登记原样相对值，后续升级/卸载按各自 cwd 解析到另一
  ; 棵树。第三字符须为反斜杠（带盘符绝对路径）才放行；
  ; /DATA=、/BACKUPS= 相对值经 PS1 预检同享拒绝。
  StrCpy $R2 $JarvisGuardDir 1 2
  ${If} $R2 != "\"
    MessageBox MB_ICONSTOP "${MSG}"
    Abort
  ${EndIf}
  ; 连续反斜杠同拒（第一百二十九批 C，同 ISS 两危险根判定与
  ; DirNameIssue、zip PS1 Assert-DirNameUsable）：本宏原始字符串
  ; 前缀判定被空段绕过，双斜杠系统/数据树装成且卸载期双斜杠
  ; 登记绕过删树护栏。自盘符后扫描相邻双反斜杠，零改动拒绝；
  ; 合法存量目录名无空段不误伤。
  StrLen $R6 $JarvisGuardDir
  IntOp $R6 $R6 - 2
  ${For} $R3 2 $R6
    StrCpy $R4 $JarvisGuardDir 2 $R3
    ${If} $R4 == "\\"
      MessageBox MB_ICONSTOP "${MSG}"
      Abort
    ${EndIf}
  ${Next}
  ; 正斜杠同拒（第一百三十批 C，同 ISS 两危险根判定与
  ; DirNameIssue、zip PS1 Assert-DirNameUsable）：本宏原始字符串
  ; 前缀判定只认反斜杠为段界，C:\Windows/Jarvis 混写系统/数据
  ; 树装成且卸载期混写登记绕过删树护栏。全串扫描正斜杠，零
  ; 改动拒绝；合法目录名本身不含 /，规范存量登记不误伤。
  StrLen $R6 $JarvisGuardDir
  IntOp $R6 $R6 - 1
  ${For} $R3 0 $R6
    StrCpy $R4 $JarvisGuardDir 1 $R3
    ${If} $R4 == "/"
      MessageBox MB_ICONSTOP "${MSG}"
      Abort
    ${EndIf}
  ${Next}
  ; . / .. 点段同拒（第一百三十一批 C，同 ISS 两危险根判定与
  ; DirNameIssue、zip PS1 Assert-DirNameUsable）：本宏原始字符串
  ; 前缀判定认不出点段解析后的真实树，zip 面此前跳过点段装成
  ; 原样登记、换面升级被名字预检挡死，卸载期点段登记绕过删树
  ; 护栏。全串扫描段界点段（含尾随），零改动拒绝；合法目录名
  ; 本身不是 . / ..，规范存量登记不误伤。
  StrLen $R6 $JarvisGuardDir
  IntOp $R6 $R6 - 3
  ${For} $R3 0 $R6
    StrCpy $R4 $JarvisGuardDir 3 $R3
    StrCpy $R5 $JarvisGuardDir 4 $R3
    ${If} $R4 == "\\.\\"
    ${OrIf} $R5 == "\\..\\"
      MessageBox MB_ICONSTOP "${MSG}"
      Abort
    ${EndIf}
  ${Next}
  StrCpy $R4 $JarvisGuardDir 2 -2
  StrCpy $R5 $JarvisGuardDir 3 -3
  ${If} $R4 == "\\."
  ${OrIf} $R5 == "\\.."
    MessageBox MB_ICONSTOP "${MSG}"
    Abort
  ${EndIf}
  ; 尾点/尾空格段同拒（第一百三十六批 C，同 ISS 两危险根判定与
  ; DirNameIssue、zip PS1 Assert-SafeDedicatedDir）：129C 空段、
  ; 130C 正斜杠、131C 点段拼写均已进本宏，段尾点/尾空格
  ; （Win32 规范化静默剥除，Windows/用户根加尾点或尾空格即
  ; 整棵树的别名拼写）此前只靠名字预检顺带拒绝，本宏原始
  ; 字符串前缀判定认不出，卸载期尾点尾空格登记绕过删树
  ; 护栏。全串扫描段尾点/空格（含尾随），零改动拒绝；段内
  ; 点/空格合法名与规范存量登记不误伤。
  StrLen $R6 $JarvisGuardDir
  IntOp $R6 $R6 - 2
  ${For} $R3 0 $R6
    StrCpy $R4 $JarvisGuardDir 2 $R3
    ${If} $R4 == ".\"
    ${OrIf} $R4 == " \"
      MessageBox MB_ICONSTOP "${MSG}"
      Abort
    ${EndIf}
  ${Next}
  StrCpy $R4 $JarvisGuardDir 1 -1
  ${If} $R4 == "."
  ${OrIf} $R4 == " "
    MessageBox MB_ICONSTOP "${MSG}"
    Abort
  ${EndIf}
  ; 8.3 短名别名段同拒（第一百三十七批 C，同 ISS 两危险根
  ; 判定与 DirNameIssue、zip PS1 名字预检）：短名是系统/用户
  ; 根的别名拼写，本宏原始字符串前缀判定认不出，卸载期短
  ; 名登记绕过删树护栏。全串扫描别名形段，零改动拒绝；非
  ; 别名形合法名与规范存量登记不误伤。
  !insertmacro JarvisRejectShortNameSegment $JarvisGuardDir "${MSG}"
  ; 数据目录与系统树：本身及子目录都拒绝
  !insertmacro JarvisRejectDirUnder "D:\JarvisData" "${MSG}"
  !insertmacro JarvisRejectDirUnder "$WINDIR" "${MSG}"
  !insertmacro JarvisRejectDirUnder "$SYSDIR" "${MSG}"
  ; 以下目录根精确拒绝（其子目录如 Program Files\Jarvis 是合法安装位置）
  !insertmacro JarvisRejectDirExact "$PROGRAMFILES" "${MSG}"
  !insertmacro JarvisRejectDirExact "$PROGRAMFILES64" "${MSG}"
  !insertmacro JarvisRejectDirExact "$PROFILE" "${MSG}"
  !insertmacro JarvisRejectDirExact "$DOCUMENTS" "${MSG}"
  !insertmacro JarvisRejectDirExact "$DESKTOP" "${MSG}"
  !insertmacro JarvisRejectDirExact "$LOCALAPPDATA" "${MSG}"
  !insertmacro JarvisRejectDirExact "$APPDATA" "${MSG}"
  !insertmacro JarvisRejectDirExact "$TEMP" "${MSG}"
  ; 共享系统根精确同拒（第一百三十八批 C）：ProgramData/
  ; profiles 根/Public 本身不作程序目录，卸载递归删同护栏。
  !insertmacro JarvisRejectSharedRootExact $JarvisGuardDir "${MSG}"
!macroend

; ---- 停服宏（第二十三批 C）----
; 覆盖升级清双引擎三根 / 卸载删整树之前，先用已装 runtime 停掉正在运行的
; Jarvis（托盘/网关 + 钉版 node sidecar + Go 引擎，src/desktop/stop.py
; 精确匹配、幂等）：进程在跑时 node.exe/go 二进制被锁，RMDir /r 静默
; 失败、File /r 撞锁，新旧混跑或半装。无旧装（首装）跳过；停不干净
; fail-closed 中止（尚未改动任何文件），不带锁硬清。同 ISS
; CloseApplications + 卸载 stop 口径。调用前须 SetOutPath "$INSTDIR"
; （-m src.desktop 以安装根为 cwd 找包）。
!macro JarvisStopRunning MSG
  ${If} ${FileExists} "$INSTDIR\runtime\python.exe"
    nsExec::ExecToLog '"$INSTDIR\runtime\python.exe" -m src.desktop stop --root "$INSTDIR" --timeout 10'
    Pop $0
    ${If} $0 != 0
      MessageBox MB_ICONSTOP "${MSG}"
      Abort
    ${EndIf}
  ${EndIf}
!macroend

; ---- 跨面第二份安装冲突宏（第二十五批 C）----
; 与 ISS ConflictingInstallDir / Install-Jarvis.ps1 Assert-NoSecondCopy
; 同口径：四安装面共用同一登记集——ISS 卸载键 {GUID}_is1 的
; InstallLocation（HKCU/HKLM）+ LIUHAO GLOBAL\Jarvis 的 InstallDir
; （本面写 HKLM、zip/ISS 写 HKCU）。登记目录存在且与 $INSTDIR 不同
; （含互为子目录）即拒绝：再装一份会覆盖快捷方式/自启/卸载登记，
; 另一份变孤儿。目录页与 Section 双设防（静默 /D= 不走目录页），
; Section 内在停服/清根/解压之前拒绝，零改动；同目录升级放行，
; .onInit 默认先沿用登记位置。
Var JarvisExistingDir
Var JarvisTargetDir

!macro JarvisCheckRegistered ROOT KEY VALUE
  ReadRegStr $JarvisExistingDir ${ROOT} "${KEY}" "${VALUE}"
  ${If} $JarvisExistingDir != ""
    ; 去尾随反斜杠后比较（ISS InstallLocation 常带尾斜杠），
    ; 盘根长度 3 不动；NSIS 字符串比较大小写不敏感，同 Windows 规则。
    StrLen $R1 $JarvisExistingDir
    ${If} $R1 > 3
      StrCpy $R2 $JarvisExistingDir 1 -1
      ${If} $R2 == "\"
        IntOp $R1 $R1 - 1
        StrCpy $JarvisExistingDir $JarvisExistingDir $R1
      ${EndIf}
    ${EndIf}
    ${If} $JarvisExistingDir != $JarvisTargetDir
    ${AndIf} ${FileExists} "$JarvisExistingDir\*.*"
      MessageBox MB_ICONSTOP "这台机器上已经安装了贾维斯：$JarvisExistingDir$\r$\n同一台机器只能有一份副本，再装到 $INSTDIR 会覆盖快捷方式/自启/卸载登记，另一份会失去卸载入口。$\r$\n未改动任何文件。请二选一：$\r$\n  1) 升级 / 修复：把程序目录改回上面的路径（默认即沿用）；$\r$\n  2) 换位置：先卸载现有副本（或删除该残留目录），再安装到 $INSTDIR。"
      Abort
    ${EndIf}
  ${EndIf}
!macroend

!macro JarvisRejectSecondCopy
  StrCpy $JarvisTargetDir $INSTDIR
  StrLen $R1 $JarvisTargetDir
  ${If} $R1 > 3
    StrCpy $R2 $JarvisTargetDir 1 -1
    ${If} $R2 == "\"
      IntOp $R1 $R1 - 1
      StrCpy $JarvisTargetDir $JarvisTargetDir $R1
    ${EndIf}
  ${EndIf}
  !insertmacro JarvisCheckRegistered HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1" "InstallLocation"
  !insertmacro JarvisCheckRegistered HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1" "InstallLocation"
  !insertmacro JarvisCheckRegistered HKLM "Software\LIUHAO GLOBAL\Jarvis" "InstallDir"
  !insertmacro JarvisCheckRegistered HKCU "Software\LIUHAO GLOBAL\Jarvis" "InstallDir"
  ; 本面 HKLM Uninstall\Jarvis 登记同查（第四十三批 C）：LIUHAO
  ; 登记已失而卸载键仍指向另一份现存副本时，第二份安装会覆盖其
  ; 卸载入口致孤儿。
  !insertmacro JarvisCheckRegistered HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "InstallLocation"
  ; 旧 32 位视图登记同查（第七十七批 C）：本面此前未切
  ; SetRegView 64，旧 NSI 装的 HKLM 登记全在 WOW6432Node；
  ; 只查原生视图会漏掉那份现存副本、装出第二份。查完恢复
  ; 64 位视图（Abort 时进程即退，无须恢复）。
  SetRegView 32
  !insertmacro JarvisCheckRegistered HKLM "Software\LIUHAO GLOBAL\Jarvis" "InstallDir"
  !insertmacro JarvisCheckRegistered HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "InstallLocation"
  SetRegView 64
!macroend

; .onInit 沿用登记位置：登记目录三件齐全才沿用（防盲目沿用错装进
; 数据目录的旧值，历史教训）；不齐全不沿用，但冲突宏仍会挡住
; 装到别处，用户改回登记目录修复或先卸载/删残留。
!macro JarvisAdoptIfValid ROOT KEY VALUE
  ReadRegStr $R0 ${ROOT} "${KEY}" "${VALUE}"
  ${If} $R0 != ""
    ${If} ${FileExists} "$R0\src\__init__.py"
    ${AndIf} ${FileExists} "$R0\runtime\pythonw.exe"
      ; 前端标志任一即可：旧安装只有 console\index.html（外部兼容
      ; 识别保留），新安装以 ui2-workbench\index.html 为标志
      ; （console 退役步3 原子批，必备清单已去 console 项）。
      ${If} ${FileExists} "$R0\ui2-workbench\index.html"
      ${OrIf} ${FileExists} "$R0\console\index.html"
        StrCpy $INSTDIR $R0
        Return
      ${EndIf}
    ${EndIf}
  ${EndIf}
!macroend


; ---- 写盘前预检（第二十六批 C，同 ISS PrepareToInstall）----
; 路径长：INSTDIR + 1 + 包内最深相对路径（ISS MaxPayloadPathLen 默认
; 160）不得超过 259，否则复制中途失败半装。保留名/尾点尾空格段：
; Win32 会静默改名或报英文错误，须在停服/清根/解压前中文拒绝
; （ISS DirNameIssue 同集 CON/PRN/AUX/NUL/COM1-9/LPT1-9 + 非法字符）。
Var JarvisSetupMutexHandle
Var JarvisDataDirOpt
Var JarvisBackupRootOpt
Var JarvisDataArg
Var JarvisBackupArg
Var JarvisLaunchArg
Var JarvisDesktopArg
Var JarvisStartMenuArg
Var JarvisInstDirOpt

Function JarvisCheckInstDirLength
  StrLen $R0 $INSTDIR
  IntOp $R0 $R0 + 161
  ${If} $R0 > 259
    MessageBox MB_ICONSTOP "安装路径过长：$INSTDIR$\r$\n包内最深文件路径加上当前目录超过 Windows 的 260 个字符上限，安装会在中途失败。$\r$\n未改动任何文件；请改选更短的目录（例如 D:\Jarvis）。"
    Abort
  ${EndIf}
FunctionEnd

Function JarvisCheckDirName
  ; 8.3 短名别名段三面一致（第一百三十七批 C，同 ISS
  ; DirNameIssue、zip PS1 Assert-DirNameUsable，数据/备份经
  ; PS1 预检同享）：短名是系统/用户根的别名拼写，护栏认不
  ; 出，预检点名拒绝零改动，请改用完整长目录名。
  !insertmacro JarvisRejectShortNameSegment $INSTDIR "安装路径不可用：$INSTDIR$\r$\n目录段含 8.3 短名别名段（例如 PROGRA~1 是 Program Files 的短名），那是系统/用户目录的别名拼写。$\r$\n未改动任何文件；请改用完整长目录名（例如 D:\Jarvis）。"
  StrCpy $JarvisGuardDir $INSTDIR
  StrLen $R9 $JarvisGuardDir
  StrCpy $R8 3
  JarvisDirNameSegmentLoop:
    ${If} $R8 > $R9
      Return
    ${EndIf}
    StrCpy $R7 $R8
    JarvisDirNameScanLoop:
      ${If} $R7 >= $R9
        Goto JarvisDirNameSegmentDone
      ${EndIf}
      StrCpy $R6 $JarvisGuardDir 1 $R7
      ${If} $R6 == "\"
        Goto JarvisDirNameSegmentDone
      ${EndIf}
      ; 正斜杠分隔符三面一致（第一百三十批 C，同 ISS DirNameIssue
      ; 与两危险根判定、zip PS1 Assert-DirNameUsable，数据/备份经
      ; PS1 预检同享）：分段只切反斜杠、非法字符集不含 /，混写
      ; 系统/数据树绕过原始字符串前缀护栏装进真实树，登记原样
      ; 混写后换面升级被 PS1 规范化判定挡死。预检零改动拒绝；
      ; 合法目录名本身不含 /，规范存量登记不误伤。
      ${If} $R6 == "/"
        MessageBox MB_ICONSTOP "安装路径不可用：$INSTDIR$\r$\n路径含正斜杠分隔符。$\r$\n未改动任何文件；请改用反斜杠分隔的普通路径（例如 D:\Jarvis）。"
        Abort
      ${EndIf}
      ; 非法字符三面一致（第一百二十八批 C，同 ISS DirNameIssue、
      ; PS1 Assert-DirNameUsable；数据/备份目录经 PS1 预检同享）：
      ; 此前只查保留名/尾点尾空格，段含 * ? 双引号 < > | 或段内
      ; 冒号（ADS 流名）一路放行到停服/清根/解压阶段才由 OS 报错
      ; 中途失败。扫描自盘符后起，盘符冒号不误伤；合法 [ ]/反引
      ; 号（127C 字面化）不拒绝。
      ${If} $R6 == "*"
      ${OrIf} $R6 == "?"
      ${OrIf} $R6 == '"'
      ${OrIf} $R6 == "<"
      ${OrIf} $R6 == ">"
      ${OrIf} $R6 == "|"
      ${OrIf} $R6 == ":"
        MessageBox MB_ICONSTOP "安装路径不可用：$INSTDIR$\r$\n目录段含 Windows 目录名不允许的字符（* ? 双引号 < > | :），这样的目录建不出来。$\r$\n未改动任何文件；请改选普通目录名（例如 D:\Jarvis）。"
        Abort
      ${EndIf}
      IntOp $R7 $R7 + 1
      Goto JarvisDirNameScanLoop
    JarvisDirNameSegmentDone:
    IntOp $R6 $R7 - $R8
    ; 连续反斜杠三面一致（第一百二十九批 C，同 ISS DirNameIssue
    ; 与两危险根判定、zip PS1 Assert-DirNameUsable，数据/备份经
    ; PS1 预检同享）：空段此前跳过，原始字符串前缀护栏被双斜杠
    ; Windows/JarvisData 树绕过装进真实树，登记原样双斜杠后换面
    ; 升级被 PS1 折叠判定挡死。非尾随的空段即连续反斜杠，预检
    ; 零改动拒绝；合法存量目录名无空段不误伤。
    ${If} $R6 == 0
    ${AndIf} $R7 < $R9
      MessageBox MB_ICONSTOP "安装路径不可用：$INSTDIR$\r$\n路径含连续反斜杠（中间有空目录段）。$\r$\n未改动任何文件；请改选普通目录名（例如 D:\Jarvis）。"
      Abort
    ${EndIf}
    ${If} $R6 > 0
      StrCpy $R5 $JarvisGuardDir $R6 $R8
      ; . / .. 点段三面一致（第一百三十一批 C，同 ISS DirNameIssue、
      ; zip PS1 Assert-DirNameUsable；数据/备份经 PS1 预检同享）：
      ; 此前靠尾点判定顺带拒绝、文案误称尾点别名，zip 面更显式
      ; 跳过点段装成原样登记、换面升级到本面才被挡死。显式点名
      ; 拒绝零改动；合法目录名本身不是 . / .. 不误伤。
      ${If} $R5 == "."
      ${OrIf} $R5 == ".."
        MessageBox MB_ICONSTOP "安装路径不可用：$INSTDIR$\r$\n路径含 . / .. 点段。$\r$\n未改动任何文件；请改用不带点段的普通路径（例如 D:\Jarvis）。"
        Abort
      ${EndIf}
      StrCpy $R4 $R5 1 -1
      ${If} $R4 == "."
      ${OrIf} $R4 == " "
        MessageBox MB_ICONSTOP "安装路径不可用：$INSTDIR$\r$\n目录段「$R5」以点或空格结尾，Windows 会自动去掉，记录的路径会对不上。$\r$\n未改动任何文件；请改选普通目录名（例如 D:\Jarvis）。"
        Abort
      ${EndIf}
      ; 段名主干（第一个点之前）查保留设备名
      StrCpy $R3 $R5
      StrCpy $R2 0
      JarvisDirNameStemLoop:
        ${If} $R2 >= $R6
          Goto JarvisDirNameStemDone
        ${EndIf}
        StrCpy $R4 $R5 1 $R2
        ${If} $R4 == "."
          StrCpy $R3 $R5 $R2
          Goto JarvisDirNameStemDone
        ${EndIf}
        IntOp $R2 $R2 + 1
        Goto JarvisDirNameStemLoop
      JarvisDirNameStemDone:
      ; 保留设备名完整集三面一致（第一百三十二批 C，同 ISS
      ; DirNameIssue、zip PS1 Assert-DirNameUsable，数据/备份经
      ; PS1 预检同享）：此前三面清单只到 CON/PRN/AUX/NUL +
      ; COM1-9/LPT1-9，漏了 Windows 同样保留的控制台设备名
      ; CONIN$/CONOUT$（NSIS 字面美元符写双写）与上标数字形
      ; COM¹/COM²/COM³、LPT¹/LPT²/LPT³（微软命名规则把上标
      ; 数字读作数字，带扩展名同样保留）——段含这类名字的
      ; 程序目录一路放行预检，停服/清根之后解压建目录才由
      ; OS 报错中途失败。预检同集零改动拒绝；COM0/LPT0 是
      ; Win32 可建的合法名，不拒绝、不误伤存量目录。
      ${If} $R3 == "CON"
      ${OrIf} $R3 == "PRN"
      ${OrIf} $R3 == "AUX"
      ${OrIf} $R3 == "NUL"
      ${OrIf} $R3 == "COM1"
      ${OrIf} $R3 == "COM2"
      ${OrIf} $R3 == "COM3"
      ${OrIf} $R3 == "COM4"
      ${OrIf} $R3 == "COM5"
      ${OrIf} $R3 == "COM6"
      ${OrIf} $R3 == "COM7"
      ${OrIf} $R3 == "COM8"
      ${OrIf} $R3 == "COM9"
      ${OrIf} $R3 == "LPT1"
      ${OrIf} $R3 == "LPT2"
      ${OrIf} $R3 == "LPT3"
      ${OrIf} $R3 == "LPT4"
      ${OrIf} $R3 == "LPT5"
      ${OrIf} $R3 == "LPT6"
      ${OrIf} $R3 == "LPT7"
      ${OrIf} $R3 == "LPT8"
      ${OrIf} $R3 == "LPT9"
      ${OrIf} $R3 == "CONIN$$"
      ${OrIf} $R3 == "CONOUT$$"
      ${OrIf} $R3 == "COM¹"
      ${OrIf} $R3 == "COM²"
      ${OrIf} $R3 == "COM³"
      ${OrIf} $R3 == "LPT¹"
      ${OrIf} $R3 == "LPT²"
      ${OrIf} $R3 == "LPT³"
        MessageBox MB_ICONSTOP "安装路径不可用：$INSTDIR$\r$\n目录段「$R5」是 Windows 保留设备名，不能用作目录名。$\r$\n未改动任何文件；请改选普通目录名（例如 D:\Jarvis）。"
        Abort
      ${EndIf}
    ${EndIf}
    IntOp $R8 $R7 + 1
    Goto JarvisDirNameSegmentLoop
FunctionEnd

; 并发互斥单一实现（第二十六批 C 安装侧、第二十八批 C 扩到卸载侧，
; 与 ISS SETUP_MUTEX_GLOBAL/LOCAL、Install-Jarvis.ps1
; Enter-SetupMutex 同名）：安装/升级/卸载只有一个能继续，第二个零
; 改动退出，避免竞态清根/删树/写登记。Global 拿不到权限时退回
; Local（同 ISS）。句柄保留到进程退出由系统回收；收尾 PS1 以
; -SetupMutexHeld 声明已持锁，不自撞。
!macro JarvisAcquireSetupMutex
  System::Call 'kernel32::CreateMutexW(i 0, i 0, w "Global\JarvisSetup-{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}") i .r0'
  System::Call 'kernel32::GetLastError() i .r1'
  ${If} $0 == 0
    System::Call 'kernel32::CreateMutexW(i 0, i 0, w "Local\JarvisSetup-{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}") i .r0'
    System::Call 'kernel32::GetLastError() i .r1'
  ${EndIf}
  StrCpy $JarvisSetupMutexHandle $0
  ${If} $1 == 183
    MessageBox MB_ICONSTOP "另一个安装/升级/卸载正在进行，请稍候。$\r$\n未改动任何文件。"
    Abort
  ${EndIf}
  ; 互斥创建全失败 fail-closed（第一百二十批 C，同 zip PS1
  ; Enter-SetupMutex throw 中止零改动与 ISS AcquireSetupMutex
  ; 创建失败返回 False）：此前 Global/Local 两次 CreateMutexW
  ; 皆返 0 时只查 183 重复、零句柄静默继续，无并发保护装/卸
  ; 与另一安装/卸载竞态清根/删树/写登记仍报成功。此时尚未
  ; 改动任何文件，中止并点名告知。
  ${If} $0 == 0
    MessageBox MB_ICONSTOP "无法取得安装互斥对象，安装/卸载已停止。$\r$\n未改动任何文件；请稍候重试。"
    Abort
  ${EndIf}
!macroend

Function un.onInit
  ; 注册表视图（第七十七批 C）：NSIS 桩是 32 位，默认 HKLM
  ; 读写落 WOW6432Node，与 ISS 面（64 位安装模式）/zip 面
  ; （64 位 PowerShell）的原生登记互相看不见——第二份守卫、
  ; 沿用、卸载清理全盲。产品 x64-only，本面全程原生 64 位
  ; 视图；旧 32 位视图登记在守卫/沿用/清理处同目录守卫下
  ; 显式查清（SetRegView 32 段），查清后恢复 64。
  SetRegView 64
  !insertmacro JarvisAcquireSetupMutex
FunctionEnd

Function .onInit
  SetRegView 64
  !insertmacro JarvisAcquireSetupMutex
  ; 显式数据/备份目录命令行（第五十三批 C，同 ISS /DATA= /BACKUPS=
  ; 与 zip PS1 -DataDir/-BackupRoot）：此前 NSI 面两者都不解析，静默
  ; 安装无法选数据目录、盖章备份根也无法单次覆盖，换面即丢选择权。
  ; 解析后拼成参数串，预检与收尾两次 PS1 调用同享（只传一处会预检
  ; 一个目录、装进另一个）；合法性/沿用老数据判定在 PS1 单一权威。
  ${GetOptions} $CMDLINE "/DATA=" $JarvisDataDirOpt
  ClearErrors
  ${GetOptions} $CMDLINE "/BACKUPS=" $JarvisBackupRootOpt
  ClearErrors
  StrCpy $JarvisDataArg ""
  ${If} $JarvisDataDirOpt != ""
    StrCpy $JarvisDataArg ' -DataDir "$JarvisDataDirOpt"'
  ${EndIf}
  StrCpy $JarvisBackupArg ""
  ${If} $JarvisBackupRootOpt != ""
    StrCpy $JarvisBackupArg ' -BackupRoot "$JarvisBackupRootOpt"'
  ${EndIf}
  ; 静默安装不拉起 GUI（同 ISS [Run] skipifsilent）：此前 /S 静默装
  ; 完仍由收尾 PS1 弹托盘/向导，无人值守场景被挂住/留孤儿进程。
  StrCpy $JarvisLaunchArg ""
  ${If} ${Silent}
    StrCpy $JarvisLaunchArg " -NoLaunch"
  ${EndIf}
  ; 桌面链/启动显式 opt-out（第五十五批 C，同 ISS desktopicon/
  ; launchnow 任务取消与 zip PS1 -NoDesktopShortcut/-NoLaunch）：
  ; 此前 NSI 面两者都无开关——桌面链由收尾 PS1 无条件创建（用户
  ; 删掉的桌面链每次升级重建），非静默脚本安装也无法抑制启动。
  ; GetOptions 精确旗标判定：值须为空串，/NODESKTOPFOO 这类带
  ; 后缀的写法值非空不命中；旗标须放在 /D= 之前（/D= 按约定
  ; 是末参，其后整段都是目录值）。
  StrCpy $JarvisDesktopArg ""
  ${GetOptions} $CMDLINE "/NODESKTOP" $R0
  ${IfNot} ${Errors}
  ${AndIf} $R0 == ""
    StrCpy $JarvisDesktopArg " -NoDesktopShortcut"
  ${EndIf}
  ClearErrors
  ${GetOptions} $CMDLINE "/NOLAUNCH" $R0
  ${IfNot} ${Errors}
  ${AndIf} $R0 == ""
    StrCpy $JarvisLaunchArg " -NoLaunch"
  ${EndIf}
  ClearErrors
  ; 开始菜单显式 opt-out（第五十六批 C，同 ISS AllowNoIcons 的
  ; /NOICONS 与 zip PS1 -NoStartMenuShortcut）：此前 NSI 面无开
  ; 关，开始菜单顶层链与 Jarvis 组链由收尾 PS1 无条件重建，
  ; 用户在 ISS 面取消开始菜单后换面覆盖即被重建。精确旗标判
  ; 定同 /NODESKTOP，旗标须在 /D= 之前。
  StrCpy $JarvisStartMenuArg ""
  ${GetOptions} $CMDLINE "/NOSTARTMENU" $R0
  ${IfNot} ${Errors}
  ${AndIf} $R0 == ""
    StrCpy $JarvisStartMenuArg " -NoStartMenuShortcut"
  ${EndIf}
  ClearErrors
  ; 显式程序目录 /D= 优先（第五十四批 C，同 ISS /DIR= 与 zip PS1
  ; -InstallDir）：NSIS 原生 /D= 本应定 $INSTDIR，但下方沿用登记
  ; （命中即 Return）与无 D 盘回退都无条件改写 $INSTDIR，静默
  ; /S /D=E:\Jarvis 此前被静默吞掉、装进登记/默认目录，第二份
  ; 守卫也看不到请求目录。/D= 按 NSIS 约定是最后一个参数、值不
  ; 加引号且可含空格，故取最后一个 " /D=" 之后的整段余串（不用
  ; GetOptions，它会在空格处截断带空格路径）；显式值在此定版后
  ; 直接 Return 跳过沿用/回退，危险目录/第二份仍由 Section 内
  ; JarvisGuardInstDir + JarvisRejectSecondCopy 零改动拒绝。
  StrCpy $JarvisInstDirOpt ""
  StrCpy $R6 $CMDLINE 3
  ${If} $R6 == "/D="
    StrCpy $JarvisInstDirOpt $CMDLINE "" 3
  ${EndIf}
  StrLen $R9 $CMDLINE
  StrCpy $R8 0
  JarvisInstDirScan:
    StrCpy $R6 $CMDLINE 4 $R8
    ${If} $R6 == " /D="
      IntOp $R5 $R8 + 4
      StrCpy $JarvisInstDirOpt $CMDLINE "" $R5
    ${EndIf}
    IntOp $R8 $R8 + 1
    ${If} $R8 < $R9
      Goto JarvisInstDirScan
    ${EndIf}
  JarvisInstDirTrim:
    StrCpy $R6 $JarvisInstDirOpt 1 -1
    ${If} $R6 == " "
      StrLen $R5 $JarvisInstDirOpt
      IntOp $R5 $R5 - 1
      StrCpy $JarvisInstDirOpt $JarvisInstDirOpt $R5
      Goto JarvisInstDirTrim
    ${EndIf}
  ${If} $JarvisInstDirOpt != ""
    StrCpy $INSTDIR $JarvisInstDirOpt
    Return
  ${EndIf}
  ; 先沿用任一安装面登记的有效安装位置（第二十五批 C）：本面 HKLM
  ; InstallDir、zip/ISS 的 HKCU InstallDir、ISS 卸载键 InstallLocation
  ; 双 hive，任一三件齐全即默认同目录升级。必须在无 D 盘回退之前，
  ; 否则 D 盘消失时回退 %LOCALAPPDATA% 会装出第二份。
  !insertmacro JarvisAdoptIfValid HKLM "Software\LIUHAO GLOBAL\Jarvis" "InstallDir"
  !insertmacro JarvisAdoptIfValid HKCU "Software\LIUHAO GLOBAL\Jarvis" "InstallDir"
  !insertmacro JarvisAdoptIfValid HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1" "InstallLocation"
  !insertmacro JarvisAdoptIfValid HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1" "InstallLocation"
  ; 本面 HKLM Uninstall\Jarvis 登记同沿用（第四十四批 C）：43C 守卫
  ; 已查此键，沿用面不查则 LIUHAO/_is1 登记已失时默认不沿用现存
  ; 副本、守卫又拒异目录，升级被卡死。
  !insertmacro JarvisAdoptIfValid HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "InstallLocation"
  ; 旧 32 位视图登记同沿用（第七十七批 C）：旧 NSI 装的 HKLM
  ; 登记只在 WOW6432Node，原生视图查不到即默认不沿用、守卫
  ; 又拒异目录，升级被卡死。沿用命中时宏内 Return 跳过下方
  ; 恢复行，.onVerifyInstDir 与 Section 段首再切 64 兜底。
  SetRegView 32
  !insertmacro JarvisAdoptIfValid HKLM "Software\LIUHAO GLOBAL\Jarvis" "InstallDir"
  !insertmacro JarvisAdoptIfValid HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "InstallLocation"
  SetRegView 64
  ; 无登记有效安装：无 D 盘时回退 %LOCALAPPDATA%\Programs\Jarvis
  ; （与 Install-Jarvis.ps1 同口径），否则默认 D:\Jarvis。
  System::Call 'kernel32::GetDriveType(t "D:\") i .r0'
  ${If} $0 == 1
    StrCpy $INSTDIR "$LOCALAPPDATA\Programs\Jarvis"
  ${Else}
    StrCpy $INSTDIR "D:\Jarvis"
  ${EndIf}
FunctionEnd

Function .onVerifyInstDir
  ; 沿用旧 32 位登记命中时 .onInit 可能停在 32 位视图，目录页
  ; 守卫前先恢复原生视图（第七十七批 C）。
  SetRegView 64
  ; 程序目录绝不能是数据目录（与 Install-Jarvis.ps1 的同名保护同口径），
  ; 也不能是盘根/系统目录/用户目录根：在解压之前拦住，避免程序文件被
  ; 解进危险目录、卸载时 RMDir /r 递归删整树（AUDIT2 A2-04）。
  !insertmacro JarvisGuardInstDir "不能把 Jarvis 装到这个目录：$INSTDIR$\r$\n它可能是数据目录（D:\JarvisData）、盘根、系统目录或用户目录根，卸载时会递归删除整个目录。$\r$\n请选一个专用目录（默认 D:\Jarvis）；数据目录仍为 D:\JarvisData，不会被删除。"
  Call JarvisCheckDirName
  Call JarvisCheckInstDirLength
  ; 已有另一份安装时改选异目录当场拒绝（第二十五批 C），不进解压。
  !insertmacro JarvisRejectSecondCopy
FunctionEnd

Section "Jarvis 程序文件" SecMain
  SetRegView 64
  ; 双引擎三根覆盖升级前整根清空（第二十一批 C，同 ISS [InstallDelete]）：
  ; File /r 只覆盖新清单里的文件，新版已删除的旧 TS 核心/旧 Go 二进制/
  ; runtime-node 多余件不清就会残留与新版混跑，组装门精确集破功。
  ; 递归删前先过目录护栏：静默安装 /D= 不走目录页 .onVerifyInstDir，
  ; 不能让清根成为绕过护栏删危险目录的通道。程序目录无用户数据。
  !insertmacro JarvisGuardInstDir "不能把 Jarvis 装到这个目录：$INSTDIR$\r$\n它可能是数据目录（D:\JarvisData）、盘根、系统目录或用户目录根。$\r$\n请选一个专用目录（默认 D:\Jarvis）；数据目录仍为 D:\JarvisData，不会被删除。"
  ; 跨面第二份冲突在停服/清根/解压前拒绝（第二十五批 C，零改动）：
  ; 静默 /D= 不走目录页，这里是唯一设防入口。
  !insertmacro JarvisRejectSecondCopy
  ; 写盘前预检（第二十六批 C，同 ISS PrepareToInstall）：保留名/
  ; 路径长/磁盘空间（400 MB，同 ISS NEEDED_MB）在停服/清根/解压前
  ; 判定，拒绝时零改动——空间不足时绝不先清根再解压中途失败。
  Call JarvisCheckDirName
  Call JarvisCheckInstDirLength
  ${DriveSpace} "$INSTDIR" "/D=F /S=M" $R0
  ${If} $R0 < 400
    MessageBox MB_ICONSTOP "磁盘空间不足：安装大约需要 400 MB，所选目录 $INSTDIR 所在盘当前只剩 $R0 MB。$\r$\n未改动任何文件；请清理空间或改选其他目录后重试。"
    Abort
  ${EndIf}
  ; 数据目录预检（第二十七批 C，补第二十六批剩余；第二十八批 C
  ; 同享降级守卫与架构/OS 环境预检，口径在 PS1 单一权威）：数据目录解析
  ; （data-dir.txt marker → 注册表 DataDir → 默认）与全套写盘前预检
  ; （数据护栏/路径长/可写/数据盘 100 MB/备份根）只在
  ; Install-Jarvis.ps1 一处实现，NSIS 不重写一份以免口径漂移。把
  ; 收尾 PS1 与版本真源临时抽到 $PLUGINSDIR 先跑 -PreflightOnly，
  ; 失败在停服/清根/解压前中止零改动——此前数据目录不安全/数据盘
  ; 满时先清根解压、收尾才拒绝，旧版已毁且半装。同 ISS
  ; PrepareToInstall / zip PS1 写盘前预检口径。备份根预检
  ; （第一百二十一批 C）：/BACKUPS= 经 $JarvisBackupArg 进本
  ; 预检，备份根绝对路径/目录名可用/可写同 ISS/zip PS1 三查，
  ; 相对/保留名/不可写备份根在停服/清根/解压前零改动拒绝，
  ; 绝不把坏备份根写进 HKCU Environment 报成功。
  InitPluginsDir
  SetOutPath "$PLUGINSDIR\jarvis-preflight"
  File "../dist/Jarvis-${VERSION}/Install-Jarvis.ps1"
  SetOutPath "$PLUGINSDIR\jarvis-preflight\src"
  File "../dist/Jarvis-${VERSION}/src/version.py"
  ; 程序/数据双向嵌套预检（第一百二十二批 C，同 ISS 向导数据页与
  ; PrepareToInstall 双向查）：/DATA= 经 $JarvisDataArg 进收尾 PS1
  ; 预检，程序在数据内在停服/清根/解压前零改动拒绝，NSI 不另查免双权威。
  ; 备份根与程序/数据双向嵌套预检（第一百二十三批 C，同 ISS
  ; PrepareToInstall 与 zip PS1 预检四向查）：$INSTDIR 与 /DATA=
  ; /BACKUPS= 一并进收尾 PS1 预检，备份根嵌套在停服/清根/解压
  ; 前零改动拒绝，NSI 不另查免双权威。
  ; 数据/备份危险根预检（第一百二十四批 C，同 ISS 向导数据页
  ; 与 PrepareToInstall、zip PS1 预检）：/DATA= /BACKUPS= 指
  ; 盘根/Windows 树/用户目录根（桌面/文档/LOCALAPPDATA/
  ; APPDATA/TEMP 本身）经本预检在停服/清根/解压前零改动
  ; 拒绝，与本面卸载 95C 精确根护栏同集，NSI 不另查免双权威。
  ; UNC 共享根预检（第一百三十三批 C，同 ISS
  ; IsDangerousDedicatedDir 与 zip PS1 预检）：/DATA=
  ; /BACKUPS= 指 \\nas\share 共享根本身经本预检零改动
  ; 拒绝，共享根之下的专用目录放行，NSI 不另查免双权威。
  nsExec::ExecToLog 'powershell -NoProfile -ExecutionPolicy Bypass -File "$PLUGINSDIR\jarvis-preflight\Install-Jarvis.ps1" -SkipCopy -PreflightOnly -SetupMutexHeld -InstallDir "$INSTDIR"$JarvisDataArg$JarvisBackupArg'
  Pop $0
  ${If} $0 != 0
    MessageBox MB_ICONSTOP "安装已中止：写盘前预检未通过（Install-Jarvis.ps1 -PreflightOnly 返回 $0，原因见上方日志）。$\r$\n未改动任何文件，现有安装不受影响；请按日志提示处理（数据目录/磁盘空间/目录权限）后重试。"
    Abort
  ${EndIf}
  SetOutPath "$INSTDIR"
  !insertmacro JarvisStopRunning "安装已中止：正在运行的贾维斯未能停干净（src.desktop stop 返回 $0），继续覆盖会撞锁半装。$\r$\n未改动任何文件；请先退出托盘图标里的贾维斯，再重新运行安装包。"
  ; 覆盖清根集与 ISS [InstallDelete] / Install-Jarvis.ps1 同集（第二十四批 C）：
  ; 只清双引擎三根时，旧 console\assets 哈希件、ui2-workbench 旧件与
  ; config 旧配置（production.yaml 等）会残留与新版混跑。程序目录无用户数据。
  ; 清根失败显性化（第一百一十二批 C）：此前十一处 RMDir/Delete 后从不
  ; 复核，旧件被锁/无权限删不掉时解压照常覆盖同名件、残留旧件与新版
  ; 混跑，必备+哈希核对只查新件在位查不出多余旧件，装后 purge 只清
  ; config 与剪枝清单救不回，安装仍报成功（zip PS1 清根 Remove-Item
  ; 在 Stop 下抛错中止、ISS 走 [InstallDelete] 原生段，唯本面静默）。
  ; 删后逐项复核残留（目录查内容、文件查存在、*.lock 查通配残留；
  ; 本不存在不误报），汇总警告点名混跑后果，静默只记日志，警告继续
  ; 不阻断（同 109/111C 口径）。
  ; 通配字符字面化（第一百二十七批 C，同 zip PS1 ConvertTo-EscapedPath /
  ; ISS DirNameIssue 登记口径）：[ ] 与反引号是合法 NTFS 目录名字符，
  ; 本面 Win32 Delete/RMDir 字面处理（通配只有 * ?，*.lock 照常），
  ; 不拒绝存量括号目录；收尾经 PS1 的文件系统 -Path 已在 PS1 面转义，
  ; 此前括号程序目录清根会误删兄弟树 config 而本树旧 lock 残留。
  RMDir /r "$INSTDIR\console\assets"
  RMDir /r "$INSTDIR\ui2-workbench"
  RMDir /r "$INSTDIR\config\production"
  RMDir /r "$INSTDIR\config\external_anchor"
  Delete "$INSTDIR\config\production.yaml"
  Delete "$INSTDIR\config\docker.env"
  Delete "$INSTDIR\config\*.lock"
  RMDir /r "$INSTDIR\sidecar"
  RMDir /r "$INSTDIR\go-engine"
  RMDir /r "$INSTDIR\runtime-node"
  RMDir /r "$INSTDIR\runtime-restic"
  StrCpy $JarvisOverlayClearResidue ""
  ${If} ${FileExists} "$INSTDIR\console\assets\*.*"
    StrCpy $JarvisOverlayClearResidue "$JarvisOverlayClearResidue console\assets"
  ${EndIf}
  ${If} ${FileExists} "$INSTDIR\ui2-workbench\*.*"
    StrCpy $JarvisOverlayClearResidue "$JarvisOverlayClearResidue ui2-workbench"
  ${EndIf}
  ${If} ${FileExists} "$INSTDIR\config\production\*.*"
    StrCpy $JarvisOverlayClearResidue "$JarvisOverlayClearResidue config\production"
  ${EndIf}
  ${If} ${FileExists} "$INSTDIR\config\external_anchor\*.*"
    StrCpy $JarvisOverlayClearResidue "$JarvisOverlayClearResidue config\external_anchor"
  ${EndIf}
  ${If} ${FileExists} "$INSTDIR\config\production.yaml"
    StrCpy $JarvisOverlayClearResidue "$JarvisOverlayClearResidue config\production.yaml"
  ${EndIf}
  ${If} ${FileExists} "$INSTDIR\config\docker.env"
    StrCpy $JarvisOverlayClearResidue "$JarvisOverlayClearResidue config\docker.env"
  ${EndIf}
  FindFirst $0 $1 "$INSTDIR\config\*.lock"
  ${If} $1 != ""
    StrCpy $JarvisOverlayClearResidue "$JarvisOverlayClearResidue config\*.lock"
    FindClose $0
  ${EndIf}
  ClearErrors
  ${If} ${FileExists} "$INSTDIR\sidecar\*.*"
    StrCpy $JarvisOverlayClearResidue "$JarvisOverlayClearResidue sidecar"
  ${EndIf}
  ${If} ${FileExists} "$INSTDIR\go-engine\*.*"
    StrCpy $JarvisOverlayClearResidue "$JarvisOverlayClearResidue go-engine"
  ${EndIf}
  ${If} ${FileExists} "$INSTDIR\runtime-node\*.*"
    StrCpy $JarvisOverlayClearResidue "$JarvisOverlayClearResidue runtime-node"
  ${EndIf}
  ${If} ${FileExists} "$INSTDIR\runtime-restic\*.*"
    StrCpy $JarvisOverlayClearResidue "$JarvisOverlayClearResidue runtime-restic"
  ${EndIf}
  ${If} $JarvisOverlayClearResidue != ""
    DetailPrint "警告：覆盖清根未完全成功，以下旧件未能删除：$JarvisOverlayClearResidue。安装继续，但残留旧件可能与新版混跑（旧界面哈希件/旧 TS 核心/旧二进制/旧配置）；请检查杀毒软件隔离区与程序目录权限后重新安装。"
    ${IfNot} ${Silent}
      MessageBox MB_ICONEXCLAMATION "警告：覆盖清根未完全成功，以下旧件未能删除：$\r$\n$JarvisOverlayClearResidue$\r$\n$\r$\n安装继续，但残留旧件可能与新版混跑（旧界面哈希件/旧 TS 核心/旧二进制/旧配置）。请检查杀毒软件隔离区与程序目录权限后重新安装。"
    ${EndIf}
  ${EndIf}
  SetOutPath "$INSTDIR"
  File /r "../dist/Jarvis-${VERSION}/*.*"
  ; 核对用 LogicLib 结构化判定（第六十六批 C）：此前 IfFileExists +2
  ; 相对跳转存在时跳过弹窗正落 Abort、缺失时弹窗后也 Abort，解压后
  ; 必中止、收尾永不执行；相对跳转落点靠数指令，禁用。
  ; REQUIRED-FILES-CHECK-BEGIN（与 src/desktop/diagnostics.py 的 _INSTALL_REQUIRED_ENTRIES 逐项一致；改动须同步四处，见 tests/test_installer_required_files.py）
  ${IfNot} ${FileExists} "$INSTDIR\src\__init__.py"
    MessageBox MB_ICONSTOP "安装不完整：缺少 src/__init__.py。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\src\gateway\__init__.py"
    MessageBox MB_ICONSTOP "安装不完整：缺少 src/gateway/__init__.py。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\src\desktop\__init__.py"
    MessageBox MB_ICONSTOP "安装不完整：缺少 src/desktop/__init__.py。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\config\logging.yaml"
    MessageBox MB_ICONSTOP "安装不完整：缺少 config/logging.yaml。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\Jarvis.bat"
    MessageBox MB_ICONSTOP "安装不完整：缺少 Jarvis.bat。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\runtime\python.exe"
    MessageBox MB_ICONSTOP "安装不完整：缺少 runtime/python.exe。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\runtime\pythonw.exe"
    MessageBox MB_ICONSTOP "安装不完整：缺少 runtime/pythonw.exe。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\scripts\jarvis_desktop.py"
    MessageBox MB_ICONSTOP "安装不完整：缺少 scripts/jarvis_desktop.py。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\START-HERE.txt"
    MessageBox MB_ICONSTOP "安装不完整：缺少 START-HERE.txt。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\ui2-workbench\index.html"
    MessageBox MB_ICONSTOP "安装不完整：缺少 ui2-workbench/index.html。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\sidecar\src\server.ts"
    MessageBox MB_ICONSTOP "安装不完整：缺少 sidecar/src/server.ts。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\go-engine\bin\jarvis-go-engine.exe"
    MessageBox MB_ICONSTOP "安装不完整：缺少 go-engine/bin/jarvis-go-engine.exe。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\runtime-node\node.exe"
    MessageBox MB_ICONSTOP "安装不完整：缺少 runtime-node/node.exe。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\runtime-node\LICENSE"
    MessageBox MB_ICONSTOP "安装不完整：缺少 runtime-node/LICENSE。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\packaging\dual-engine-manifest.json"
    MessageBox MB_ICONSTOP "安装不完整：缺少 packaging/dual-engine-manifest.json。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\compliance\DUAL-ENGINE-SBOM.json"
    MessageBox MB_ICONSTOP "安装不完整：缺少 compliance/DUAL-ENGINE-SBOM.json。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\runtime-restic\restic.exe"
    MessageBox MB_ICONSTOP "安装不完整：缺少 runtime-restic/restic.exe。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\runtime-restic\LICENSE"
    MessageBox MB_ICONSTOP "安装不完整：缺少 runtime-restic/LICENSE。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\packaging\restic-manifest.json"
    MessageBox MB_ICONSTOP "安装不完整：缺少 packaging/restic-manifest.json。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\src\integrations\activepieces\runtime\node_modules\@activepieces\piece-http\package.json"
    MessageBox MB_ICONSTOP "安装不完整：缺少 src/integrations/activepieces/runtime/node_modules/@activepieces/piece-http/package.json。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\src\integrations\activepieces\runtime\runner.cjs"
    MessageBox MB_ICONSTOP "安装不完整：缺少 src/integrations/activepieces/runtime/runner.cjs。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\packaging\activepieces-manifest.json"
    MessageBox MB_ICONSTOP "安装不完整：缺少 packaging/activepieces-manifest.json。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\runtime-agent-desktop\agent-desktop.exe"
    MessageBox MB_ICONSTOP "安装不完整：缺少 runtime-agent-desktop/agent-desktop.exe。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\runtime-agent-desktop\LICENSE"
    MessageBox MB_ICONSTOP "安装不完整：缺少 runtime-agent-desktop/LICENSE。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\packaging\agent-desktop-manifest.json"
    MessageBox MB_ICONSTOP "安装不完整：缺少 packaging/agent-desktop-manifest.json。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\assets\jarvis.ico"
    MessageBox MB_ICONSTOP "安装不完整：缺少 assets/jarvis.ico。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\ui2-workbench\manifest.webmanifest"
    MessageBox MB_ICONSTOP "安装不完整：缺少 ui2-workbench/manifest.webmanifest。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\ui2-workbench\icons\icon-192.png"
    MessageBox MB_ICONSTOP "安装不完整：缺少 ui2-workbench/icons/icon-192.png。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\ui2-workbench\icons\icon-512.png"
    MessageBox MB_ICONSTOP "安装不完整：缺少 ui2-workbench/icons/icon-512.png。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\src\desktop\assets\xiaotie.ico"
    MessageBox MB_ICONSTOP "安装不完整：缺少 src/desktop/assets/xiaotie.ico。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\src\desktop\assets\tray\idle.ico"
    MessageBox MB_ICONSTOP "安装不完整：缺少 src/desktop/assets/tray/idle.ico。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\src\desktop\assets\tray\working.ico"
    MessageBox MB_ICONSTOP "安装不完整：缺少 src/desktop/assets/tray/working.ico。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\src\desktop\assets\tray\waiting.ico"
    MessageBox MB_ICONSTOP "安装不完整：缺少 src/desktop/assets/tray/waiting.ico。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\src\desktop\assets\tray\error.ico"
    MessageBox MB_ICONSTOP "安装不完整：缺少 src/desktop/assets/tray/error.ico。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ${IfNot} ${FileExists} "$INSTDIR\src\desktop\assets\tray\stopped.ico"
    MessageBox MB_ICONSTOP "安装不完整：缺少 src/desktop/assets/tray/stopped.ico。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
    Abort
  ${EndIf}
  ; REQUIRED-FILES-CHECK-END
  ; 随包哈希清单必须在位（缺失 = 安装包不完整，哈希无从比对，显性失败）。
  ; NSIS 无原生 SHA256（不引入第三方 Crypto 插件），逐项哈希比对由下面
  ; 调用的 Install-Jarvis.ps1 -SkipCopy（Test-RequiredFileHashes）执行。
  ${IfNot} ${FileExists} "$INSTDIR\install-manifest.json"
    MessageBox MB_ICONSTOP "安装不完整：缺少 install-manifest.json（安装哈希清单）。$\r$\n请用同一个安装包重新安装。"
    Abort
  ${EndIf}
  ; 卸载入口与跨面登记在收尾 PS1 之前写（第二十七批 C）：收尾失败
  ; 半装时用户仍有卸载入口清理残树，其它安装面也能检测到这份副本；
  ; 此前登记在收尾之后，半装无卸载入口且对第二份检测不可见。
  ; 卸载器本体写失败显性化（第一百一十三批 C）：此前 WriteUninstaller
  ; 写后从不查错误标志、也不复核在位，旧卸载器被锁/杀毒隔离/无权限
  ; 写不进时覆盖升级留旧版卸载器（旧卸载逻辑清不掉新版残留）、新装
  ; 则下面 UninstallString/QuietUninstallString 与开始菜单卸载链指向
  ; 缺失 exe；必备+哈希核对查不到（卸载器安装时生成、不在随包清单），
  ; 安装仍报成功。ISS 面卸载器 Inno 原生写失败不静默、zip PS1 只在
  ; 卸载器实存时建卸载链/写静默串，唯本面静默。写前清标志、写后查
  ; 标志（旧件在位但覆写失败时只查存在看不出）并复核在位，失败警告
  ; 点名后果、静默只记日志、警告继续不阻断（同 112C 口径：登记与
  ; 收尾照常，用户仍可手动删目录或重装修复卸载入口）。
  StrCpy $JarvisUninstallerWriteFailed 0
  ClearErrors
  WriteUninstaller "$INSTDIR\Uninstall-Jarvis.exe"
  IfErrors 0 +2
    StrCpy $JarvisUninstallerWriteFailed 1
  ClearErrors
  ${IfNot} ${FileExists} "$INSTDIR\Uninstall-Jarvis.exe"
    StrCpy $JarvisUninstallerWriteFailed 1
  ${EndIf}
  ${If} $JarvisUninstallerWriteFailed == 1
    DetailPrint "警告：卸载器写入失败（Uninstall-Jarvis.exe 未能写入或更新），安装继续；应用和功能的卸载入口可能指向缺失文件或旧版卸载器（旧卸载逻辑可能清不掉新版残留），请检查杀毒软件隔离区与程序目录权限后重新安装，或手动删除程序目录。"
    ${IfNot} ${Silent}
      MessageBox MB_ICONEXCLAMATION "警告：卸载器写入失败（Uninstall-Jarvis.exe 未能写入或更新）。$\r$\n$\r$\n安装继续，但应用和功能的卸载入口可能指向缺失文件或旧版卸载器（旧卸载逻辑可能清不掉新版残留）。请检查杀毒软件隔离区与程序目录权限后重新安装，或手动删除程序目录。"
    ${EndIf}
  ${EndIf}
  ; 核心登记写失败显性化（第一百零四批 C，同 zip PS1 警告继续
  ; 口径）：HKLM InstallDir/Version 是其它安装面第二份检测与
  ; 降级守卫 fallback 所读，此前写后从不查错误标志，注册表
  ; ACL/策略拒绝时副本对其它面不可见或 Version 陈旧而安装报
  ; 成功。写前清标志、写后查标志，警告进日志不阻断（HKCU
  ; 三值由收尾 PS1 写并同口径警告）。
  ClearErrors
  WriteRegStr HKLM "Software\LIUHAO GLOBAL\Jarvis" "InstallDir" "$INSTDIR"
  WriteRegStr HKLM "Software\LIUHAO GLOBAL\Jarvis" "Version" "${VERSION}"
  IfErrors 0 +2
    DetailPrint "警告：写入安装登记失败，安装继续；其它安装包可能检测不到这份副本，跨用户卸载可能清不到数据痕迹。"
  ClearErrors
  ; 卸载显示名三面统一（第八十一批 C，同 ISS 面
  ; UninstallDisplayName 声明）：此前本面写「Jarvis 版本号」无
  ; 品牌后缀、ISS 面只写 AppName 无版本号，同一产品在应用和
  ; 功能里两个名字；统一为 AppVerName 式「Jarvis · 贾维斯
  ; 版本号」。旧登记由 PS1/ISS 换面覆盖同目录同步回填（63C
  ; 同段），zip 面无卸载器不新建入口。
  ; 卸载入口写失败显性化（第一百零五批 C，104C 遗留，同 zip PS1
  ; catch 警告继续口径）：本面 HKLM 卸载入口写（DisplayName..
  ; NoRepair，含 UninstallString/InstallLocation 与降级守卫
  ; fallback 所读 DisplayVersion）此前从不查错误标志，注册表
  ; ACL/策略拒绝时应用和功能显旧版/无卸载入口而安装报成功。
  ; 分段清/查错误标志汇总（WordFind/GetTime/GetSize 可能置标志，
  ; 不得掩盖或误报写失败），警告进日志不阻断。
  StrCpy $JarvisUninstallRegFailed 0
  ClearErrors
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "DisplayName" "Jarvis · 贾维斯 ${VERSION}"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "DisplayVersion" "${VERSION}"
  IfErrors 0 +2
    StrCpy $JarvisUninstallRegFailed 1
  ClearErrors
  ; 数字版号登记（第八十六批 C）：三面卸载登记此前只有文字
  ; DisplayVersion，都不写 Windows Installer 登记标配的数字
  ; VersionMajor/VersionMinor，winget/Intune/SCCM 按数字版号
  ; 做清单检测时同产品读不到版号。主/次号从 ${VERSION} 派生
  ; （版本真源注入值，绝不写死、升版不陈旧），收尾 PS1 之前
  ; 写齐（27C 半装入口完整）；旧登记由 PS1/ISS 换面覆盖同
  ; 目录同步回填（63C 同段只刷 DisplayVersion 会留数字版号
  ; 陈旧），zip 面无卸载器不新建入口。
  ${WordFind} "${VERSION}" "." "+1" $R2
  ${WordFind} "${VERSION}" "." "+2" $R3
  ClearErrors
  WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "VersionMajor" $R2
  WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "VersionMinor" $R3
  ; 产品语言登记（第八十七批 C）：产品界面中文（本面仅
  ; SimpChinese、ISS 默认 chinesesimplified、zip PS1 中文），
  ; 但三面此前都不显式写标准 Language DWORD，清单/库存工具
  ; 按语言检测同产品读不到。写 zh-CN 2052，收尾 PS1 之前写
  ; 齐（27C 半装入口完整）；旧登记由 PS1/ISS 换面覆盖同目录
  ; 同步回填（63C 同段），zip 面无卸载器不新建入口。
  WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "Language" 2052
  ; 安装来源登记（第八十八批 C）：三面卸载登记此前都不写
  ; 标准 InstallSource，清单/支持工具读不到这份副本从哪装
  ; 的。写安装器所在目录 $EXEDIR，收尾 PS1 之前写齐（27C
  ; 半装入口完整）；收尾 PS1 在 $INSTDIR 运行、其
  ; $PSScriptRoot 是安装目录本身，-SkipCopy 面绝不回填此值
  ; 覆盖真源。旧登记由 PS1（zip 源目录）/ISS（{src}）换面
  ; 覆盖同目录同步回填，zip 面无卸载器不新建入口。
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "InstallSource" "$EXEDIR"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "Publisher" "LIUHAO GLOBAL"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "UninstallString" '"$INSTDIR\Uninstall-Jarvis.exe"'
  ; 静默卸载登记（第七十三批 C，同 ISS 面 Inno 自动写的
  ; QuietUninstallString）：本面卸载器本身支持 /S，但手写登记
  ; 此前只有 UninstallString，winget/Intune/脚本读
  ; QuietUninstallString 找不到静默命令即回退交互卸载器，
  ; 无人值守卸载挂在确认页。旧登记由 PS1/ISS 换面覆盖同目录
  ; 同步回填（63C 同段），zip 面无卸载器不新建入口。
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "QuietUninstallString" '"$INSTDIR\Uninstall-Jarvis.exe" /S'
  ; 卸载图标登记（第八十五批 C）：本面与 ISS 面自有登记都写
  ; DisplayIcon，但 63C 跨面同步此前从不回填，换面覆盖同目录
  ; 后旧登记图标缺失/陈旧、应用和功能显默认空白图标；旧登记
  ; 由 PS1/ISS 换面覆盖同目录同步回填（图标在位才写），zip
  ; 面无卸载器不新建入口。
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "DisplayIcon" "$INSTDIR\assets\jarvis.ico"
  ; 使用说明登记（第七十八批 C）：START-HERE.txt 是三面必需文件、
  ; 开始菜单「使用说明」链也指向它，但三面卸载登记此前都不写
  ; Readme，应用和功能/控制面板详情里使用说明无入口，用户只能
  ; 靠开始菜单链找。旧登记由 PS1/ISS 换面覆盖同目录同步回填
  ; （63C 同段），zip 面无卸载器不新建入口。
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "Readme" "$INSTDIR\START-HERE.txt"
  ; 发布者/更新链接登记（第七十九批 C，同 ISS 面 AppPublisherURL/
  ; AppUpdatesURL 声明）：公网发布页是 README 声明的获取与安装
  ; 唯一入口，但三面卸载登记此前都不写 URLInfoAbout/
  ; URLUpdateInfo，应用和功能详情里发布者网站与更新信息无链接。
  ; 旧登记由 PS1/ISS 换面覆盖同目录同步回填（63C 同段），zip 面
  ; 无卸载器不新建入口。
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "URLInfoAbout" "https://yhd952700-prog.github.io/liuhao-release/"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "URLUpdateInfo" "https://yhd952700-prog.github.io/liuhao-release/"
  ; 支持链接登记（第八十批 C，同 ISS 面 AppSupportURL 声明）：
  ; 79C 补齐发布者/更新链接后，三面卸载登记仍都不写 HelpLink，
  ; 应用和功能详情里支持/帮助无链接。旧登记由 PS1/ISS 换面覆盖
  ; 同目录同步回填（63C 同段），zip 面无卸载器不新建入口。
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "HelpLink" "https://yhd952700-prog.github.io/liuhao-release/"
  ; 产品说明登记（第八十二批 C，同 ISS 面 AppComments 声明）：
  ; 链接与显示名补齐后，三面卸载登记仍都不写 Comments，应用
  ; 和功能详情里无产品说明。旧登记由 PS1/ISS 换面覆盖同目录
  ; 同步回填（63C 同段），zip 面无卸载器不新建入口。
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "Comments" "Jarvis · 贾维斯 AI 员工平台"
  ; 联系方式登记（第八十三批 C，同 ISS 面 AppContact 声明）：
  ; 链接、显示名与产品说明补齐后，三面卸载登记仍都不写
  ; Contact，应用和功能详情里无联系方式。旧登记由 PS1/ISS
  ; 换面覆盖同目录同步回填（63C 同段），zip 面无卸载器不
  ; 新建入口，三面同一联系方式（公司邮箱 + WhatsApp）。
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "Contact" "info@liuhaoglobal.com · WhatsApp +852 9871 8421"
  ; 支持电话登记（第八十四批 C，同 ISS 面 AppSupportPhone
  ; 声明）：83C 补 Contact 后，三面卸载登记仍都不写
  ; HelpTelephone，应用和功能支持信息里支持电话一栏空白。
  ; 旧登记由 PS1/ISS 换面覆盖同目录同步回填（63C 同段），
  ; zip 面无卸载器不新建入口，三面同一支持电话（明示
  ; WhatsApp，不冒充语音电话）。
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "HelpTelephone" "WhatsApp +852 9871 8421"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "InstallLocation" "$INSTDIR"
  IfErrors 0 +2
    StrCpy $JarvisUninstallRegFailed 1
  ClearErrors
  ; 大小/日期登记（第七十五批 C，同 ISS 面 Inno 自动写的
  ; EstimatedSize/InstallDate）：手写登记此前两值皆无，应用和
  ; 功能/winget/Intune 清单里 ISS 装的有大小与安装日期、NSI 装
  ; 的同产品两栏空白；换面覆盖的 63C 同步此前也不回填。日期取
  ; 安装日 yyyyMMdd（GetTime 本地时，月/日补零），大小实测程序
  ; 树 KB（GetSize，收尾 PS1 只加快捷方式/标记，误差可忽略，
  ; 本就是 Estimated）。旧登记由 PS1/ISS 换面覆盖同目录同步
  ; 回填（63C 同段），zip 面无卸载器不新建入口。
  ${GetTime} "" "L" $R2 $R3 $R4 $R5 $R6 $R7 $R8
  ${If} $R3 < 10
    StrCpy $R3 "0$R3"
  ${EndIf}
  ${If} $R2 < 10
    StrCpy $R2 "0$R2"
  ${EndIf}
  ClearErrors
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "InstallDate" "$R4$R3$R2"
  IfErrors 0 +2
    StrCpy $JarvisUninstallRegFailed 1
  ClearErrors
  ${GetSize} "$INSTDIR" "/S=0K" $R2 $R3 $R4
  ClearErrors
  WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "EstimatedSize" $R2
  ; 无修改/修复入口登记（第七十六批 C）：三面都没有 ModifyPath
  ; 修改程序，本面手写登记此前不写 NoModify/NoRepair，应用和
  ; 功能给 NSI 入口留一个无修改程序可去的「修改」按钮（Windows
  ; 回退到 UninstallString，点修改可能拉起卸载器），ISS 入口则
  ; 只有卸载。两 DWORD 写 1 与产品实际形态一致；旧登记由
  ; PS1/ISS 换面覆盖同目录同步回填（63C 同段），zip 面无卸载
  ; 器不新建入口。
  WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "NoModify" 1
  WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "NoRepair" 1
  IfErrors 0 +2
    StrCpy $JarvisUninstallRegFailed 1
  ClearErrors
  ${If} $JarvisUninstallRegFailed == 1
    DetailPrint "警告：写入卸载入口登记失败，安装继续；应用和功能可能仍显示旧版本或没有卸载入口。"
  ${EndIf}
  ; 旧 32 位视图登记清理（第七十七批 C）：旧 NSI 装的卸载项与
  ; HKLM LIUHAO 登记在 WOW6432Node，本次原生登记写完后同目录
  ; 的旧项不清，应用和功能留两个入口、旧项版本陈旧。只删指向
  ; 本目录的，指向别处绝不动；清完恢复 64 位视图再跑收尾 PS1。
  ; 删除失败显性化（第一百零六批 C，同 zip PS1 catch 警告继续）：
  ; 只查两哨兵删除（刚读到 InstallLocation 的卸载键、刚读到
  ; InstallDir 值）的错误标志，Version/DataDir 可能不存在不查
  ; 免误报（同键 ACL 拒绝时哨兵必先失败）；ReadRegStr 缺值亦置
  ; 错误标志，哨兵删除前先 ClearErrors、删后清标志不污染下游。
  StrCpy $JarvisLegacyRegDeleteFailed 0
  SetRegView 32
  ReadRegStr $R0 HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "InstallLocation"
  ${If} $R0 == $INSTDIR
  ${OrIf} $R0 == "$INSTDIR\"
    ClearErrors
    DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis"
    IfErrors 0 +2
      StrCpy $JarvisLegacyRegDeleteFailed 1
    ClearErrors
  ${EndIf}
  ReadRegStr $R0 HKLM "Software\LIUHAO GLOBAL\Jarvis" "InstallDir"
  ${If} $R0 == $INSTDIR
  ${OrIf} $R0 == "$INSTDIR\"
    ClearErrors
    DeleteRegValue HKLM "Software\LIUHAO GLOBAL\Jarvis" "InstallDir"
    IfErrors 0 +2
      StrCpy $JarvisLegacyRegDeleteFailed 1
    ClearErrors
    DeleteRegValue HKLM "Software\LIUHAO GLOBAL\Jarvis" "Version"
    DeleteRegValue HKLM "Software\LIUHAO GLOBAL\Jarvis" "DataDir"
    ClearErrors
  ${EndIf}
  SetRegView 64
  ${If} $JarvisLegacyRegDeleteFailed == 1
    DetailPrint "警告：清理旧版卸载入口登记失败，安装继续；应用和功能可能仍显示重复的旧入口。"
  ${EndIf}
  ; 跨面版本登记（第六十三批 C）：本面 HKLM Version/DisplayVersion 上面
  ; 已写新版；ISS _is1 两蜂巢 DisplayVersion 由收尾 PS1 同目录同步刷新，
  ; ISS/zip 覆盖本面时同理刷新本面 HKLM 版本登记，不留陈旧版号。
  ; 安装收尾（数据目录、快捷方式、首次启动）与 zip 安装共用 Install-Jarvis.ps1；
  ; 升级环境下发亦在收尾 PS1 单一权威（第五十七批 C）：未盖章/半盖章
  ; 覆盖时清陈旧 JARVIS_UPGRADE_PUBLIC_KEY/MANIFEST_URL，同 ISS 无
  ; 注入宏 ssPostInstall 删值，NSI 不另写 HKCU Environment 免双权威。
  ; 清除失败由收尾 PS1 删后回读警告（第一百零八批 C，同 ISS 跟踪
  ; 删值汇总警告）：旧信任锚残留时自动升级仍指向旧渠道，不静默。
  ; 旧快捷方式删除失败由收尾 PS1 删后复核收集残留警告（第一百
  ; 零九批 C，同 ISS 跟踪删链汇总警告）：opt-out/去重删不掉的
  ; 链仍残留时不静默，NSI 不另删链免双权威。
  ; data-dir.txt marker/回执/说明三写失败由收尾 PS1 抛错、此处
  ; 非零中止告知（第一百一十一批 C，同 ISS 跟踪三写返回值
  ; 汇总警告）：旧 marker 指旧数据目录时绝不报安装成功，
  ; NSI 不另写 marker 免双权威。
  ; 快捷方式创建失败由收尾 PS1 逐链 try+保存后复核、收集汇
  ; 总警告继续（第一百一十四批 C，同 ISS [Icons] 原生创建
  ; 失败显性）：此前 Save() 抛错使收尾非零、本面中止报
  ; 整装失败，而程序文件/登记已完成；入口缺失只警告点名，
  ; NSI 不另建链免双权威。
  ; 装后自动启动失败由收尾 PS1 try 包裹警告继续（第一百一十五批 C，同 ISS
  ; [Run] postinstall nowait 不以启动成败判安装）：此前
  ; 裸 Start-Process 抛错使收尾非零、本面中止报整装失败，而程
  ; 序已全部装好；启动失败只警告点名手动入口，NSI 不另拉起免双
  ; 权威。
  ; 空组目录删除失败由收尾 PS1 删后复核收集残留汇总警告继续
  ; （第一百一十七批 C，同 ISS 四处空组目录跟踪 helper 汇总
  ; 警告）：空 Jarvis 组目录被锁/无权限残留开始菜单只警告
  ; 点名，不判整装失败，NSI 不另删组目录免双权威。
  ; 组链清旧/空组目录删除失败由收尾 PS1 删后复核收集残留汇总
  ; 警告继续（第一百一十六批 C，同 ISS [InstallDelete] {group}
  ; 整组清原生失败显性）：此前裸 Remove-Item 抛错使收尾非零、
  ; 本面中止报整装失败，而程序文件/登记已完成；清旧失败只警
  ; 告点名残留，NSI 不另删链免双权威。
  nsExec::ExecToLog 'powershell -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\Install-Jarvis.ps1" -SkipCopy -SetupMutexHeld$JarvisDataArg$JarvisBackupArg$JarvisDesktopArg$JarvisStartMenuArg$JarvisLaunchArg'
  Pop $0
  ${If} $0 != 0
    MessageBox MB_ICONSTOP "安装收尾失败（Install-Jarvis.ps1 返回 $0）。程序文件已解压到 $INSTDIR，可以手动双击 Install-Jarvis.bat 重试。"
    Abort
  ${EndIf}
SectionEnd

Var JarvisDataDir

; 卸载清自有数据目录运行痕迹（第二十七批 C，同 ISS
; CurUninstallStepChanged）：run\instance.json（含 pid/地址）、
; config\current_url.txt、.jarvis-startup-probe-* 留着等于把「上次
; 怎么登录」写在磁盘上。只清本副本自有数据目录：注册表 DataDir 且
; 其 InstallLocation 指向本目录优先（Unicode 原生，中文路径准确），
; 否则程序目录 data-dir.txt marker（UTF-8 BOM 按 ANSI 读入为三字符
; 前缀，剥掉后用；中文路径 marker 在此面可能乱码而删不到，注册表
; 面覆盖 ISS 装过的副本，如实登记）。数据本体一律保留。
Function un.JarvisCleanDataTraces
  StrCpy $JarvisDataDir ""
  ReadRegStr $R0 HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1" "InstallLocation"
  ${If} $R0 == $INSTDIR
  ${OrIf} $R0 == "$INSTDIR\"
    ReadRegStr $JarvisDataDir HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1" "DataDir"
  ${EndIf}
  ${If} $JarvisDataDir == ""
    ReadRegStr $R0 HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1" "InstallLocation"
    ${If} $R0 == $INSTDIR
    ${OrIf} $R0 == "$INSTDIR\"
      ReadRegStr $JarvisDataDir HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1" "DataDir"
    ${EndIf}
  ${EndIf}
  ; 跨面登记 DataDir（第二十九批 C）：zip/NSI 面收尾 PS1 把数据目录
  ; 写进 LIUHAO 登记（Unicode 原生），中文数据路径不再靠 marker 的
  ; ANSI 读入猜。InstallDir 指向本目录才认，防清到另一份副本痕迹。
  ${If} $JarvisDataDir == ""
    ReadRegStr $R0 HKCU "Software\LIUHAO GLOBAL\Jarvis" "InstallDir"
    ${If} $R0 == $INSTDIR
    ${OrIf} $R0 == "$INSTDIR\"
      ReadRegStr $JarvisDataDir HKCU "Software\LIUHAO GLOBAL\Jarvis" "DataDir"
    ${EndIf}
  ${EndIf}
  ${If} $JarvisDataDir == ""
    ReadRegStr $R0 HKLM "Software\LIUHAO GLOBAL\Jarvis" "InstallDir"
    ${If} $R0 == $INSTDIR
    ${OrIf} $R0 == "$INSTDIR\"
      ReadRegStr $JarvisDataDir HKLM "Software\LIUHAO GLOBAL\Jarvis" "DataDir"
    ${EndIf}
  ${EndIf}
  ${If} $JarvisDataDir == ""
  ${AndIf} ${FileExists} "$INSTDIR\data-dir.txt"
    FileOpen $R0 "$INSTDIR\data-dir.txt" r
    FileRead $R0 $JarvisDataDir
    FileClose $R0
    StrCpy $R1 $JarvisDataDir 1 1
    StrCpy $R2 $JarvisDataDir 1 4
    ${If} $R1 != ":"
    ${AndIf} $R2 == ":"
      StrCpy $JarvisDataDir $JarvisDataDir "" 3
    ${EndIf}
    JarvisTrimDataDir:
      StrCpy $R1 $JarvisDataDir 1 -1
      ${If} $R1 == "$\r"
      ${OrIf} $R1 == "$\n"
        StrLen $R2 $JarvisDataDir
        IntOp $R2 $R2 - 1
        StrCpy $JarvisDataDir $JarvisDataDir $R2
        Goto JarvisTrimDataDir
      ${EndIf}
  ${EndIf}
  StrLen $R0 $JarvisDataDir
  ${If} $R0 > 3
  ${AndIf} ${FileExists} "$JarvisDataDir\*.*"
    Delete "$JarvisDataDir\run\instance.json"
    Delete "$JarvisDataDir\config\current_url.txt"
    Delete "$JarvisDataDir\.jarvis-startup-probe-*"
    ; 删后复核（第一百零一批 C，同第一百批 C 免密凭据族）：
    ; 此前三处 Delete 后不复核，痕迹被锁（桌面壳/杀毒占用）
    ; 残留时卸载仍报成功、退出码 0，「上次怎么登录、数据在
    ; 哪」仍写在磁盘上。任一残留即显性警告+非零退出；静默
    ; 卸载不弹框、只记日志。
    ${If} ${FileExists} "$JarvisDataDir\run\instance.json"
    ${OrIf} ${FileExists} "$JarvisDataDir\config\current_url.txt"
    ${OrIf} ${FileExists} "$JarvisDataDir\.jarvis-startup-probe-*"
      DetailPrint "警告：运行痕迹未能完全删除，仍有残留：$JarvisDataDir（run\instance.json / config\current_url.txt / .jarvis-startup-probe-*）"
      ${IfNot} ${Silent}
        MessageBox MB_ICONSTOP "运行痕迹未能完全删除，仍有残留：$\r$\n$JarvisDataDir$\r$\n（run\instance.json / config\current_url.txt / .jarvis-startup-probe-*）$\r$\n$\r$\n里面记录上次控制台地址与数据位置，切勿以为已清除。请重启电脑后手动删除以上文件。"
      ${EndIf}
      SetErrorLevel 1
    ${EndIf}
    ; 本机免密登录凭据族（第七十一批 C，同 ISS）：desktop\auto-login.bin
    ; 是 DPAPI 加密的登录口令、auto-login-consent.json 是免密同意
    ; 记录，启动时凭此免密直登；.tmp 为写盘中途强杀残件
    ; （auto-login.tmp 同为 DPAPI 密文）。此前卸载不删这一族，
    ; 保留数据目录（默认/静默默认）重装即静默恢复免密登录。
    ; 无条件同删，数据本体其余部分照常保留。
    Delete "$JarvisDataDir\desktop\auto-login.bin"
    Delete "$JarvisDataDir\desktop\auto-login.tmp"
    Delete "$JarvisDataDir\desktop\auto-login-consent.json"
    Delete "$JarvisDataDir\desktop\auto-login-consent.tmp"
    ; 删后复核（第一百批 C，同 ISS 残留清单与 zip 指引复核门）：
    ; 此前四处 Delete 后不复核，凭据被锁（桌面壳/杀毒占用）残留
    ; 时卸载仍报成功、退出码 0，保留数据目录（默认/静默默认）
    ; 重装即静默恢复免密登录。任一残留即显性警告+非零退出；
    ; 静默卸载不弹框、只记日志。
    ${If} ${FileExists} "$JarvisDataDir\desktop\auto-login.bin"
    ${OrIf} ${FileExists} "$JarvisDataDir\desktop\auto-login.tmp"
    ${OrIf} ${FileExists} "$JarvisDataDir\desktop\auto-login-consent.json"
    ${OrIf} ${FileExists} "$JarvisDataDir\desktop\auto-login-consent.tmp"
      DetailPrint "警告：本机免密登录凭据未能完全删除，仍有残留：$JarvisDataDir\desktop\auto-login*"
      ${IfNot} ${Silent}
        MessageBox MB_ICONSTOP "本机免密登录凭据未能完全删除，仍有残留：$\r$\n$JarvisDataDir\desktop\auto-login*$\r$\n$\r$\n保留数据目录重装会静默恢复免密登录，切勿以为已清除。请重启电脑后手动删除该族文件。"
      ${EndIf}
      SetErrorLevel 1
    ${EndIf}
    ; legacy 默认数据目录的上一级痕迹（第三十五批 C，同 ISS）：
    ; bootstrap.log/desktop.json 只在本实例数据目录就是旧默认
    ; %LOCALAPPDATA%\Jarvis\data 时才清，否则属于别的副本。
    ${If} $JarvisDataDir == "$LOCALAPPDATA\Jarvis\data"
    ${OrIf} $JarvisDataDir == "$LOCALAPPDATA\Jarvis\data\"
      Delete "$LOCALAPPDATA\Jarvis\logs\bootstrap.log"
      ; bootstrap.log 轮转族同删（第六十八批 C，同 ISS）：.1/.2
      ; 轮转件、.lock 写锁、.rolltmp-* 强杀残件，只删本体留堆栈/路径。
      Delete "$LOCALAPPDATA\Jarvis\logs\bootstrap.log.1"
      Delete "$LOCALAPPDATA\Jarvis\logs\bootstrap.log.2"
      Delete "$LOCALAPPDATA\Jarvis\logs\bootstrap.log.lock"
      Delete "$LOCALAPPDATA\Jarvis\logs\bootstrap.log.rolltmp-*"
      Delete "$LOCALAPPDATA\Jarvis\desktop.json"
      ; 删后复核（第一百零一批 C，同上）：bootstrap.log 族与
      ; desktop.json 被锁残留时卸载仍报成功，含堆栈/路径的
      ; 日志与上次数据目录记录仍留盘。任一残留即显性警告+
      ; 非零退出；静默卸载不弹框、只记日志。
      ${If} ${FileExists} "$LOCALAPPDATA\Jarvis\logs\bootstrap.log"
      ${OrIf} ${FileExists} "$LOCALAPPDATA\Jarvis\logs\bootstrap.log.1"
      ${OrIf} ${FileExists} "$LOCALAPPDATA\Jarvis\logs\bootstrap.log.2"
      ${OrIf} ${FileExists} "$LOCALAPPDATA\Jarvis\logs\bootstrap.log.lock"
      ${OrIf} ${FileExists} "$LOCALAPPDATA\Jarvis\logs\bootstrap.log.rolltmp-*"
      ${OrIf} ${FileExists} "$LOCALAPPDATA\Jarvis\desktop.json"
        DetailPrint "警告：运行痕迹未能完全删除，仍有残留：$LOCALAPPDATA\Jarvis（logs\bootstrap.log* / desktop.json）"
        ${IfNot} ${Silent}
          MessageBox MB_ICONSTOP "运行痕迹未能完全删除，仍有残留：$\r$\n$LOCALAPPDATA\Jarvis$\r$\n（logs\bootstrap.log* / desktop.json）$\r$\n$\r$\n里面可能仍有含堆栈/路径的日志与上次数据目录记录，切勿以为已清除。请重启电脑后手动删除以上文件。"
        ${EndIf}
        SetErrorLevel 1
      ${EndIf}
    ${EndIf}
  ${EndIf}
FunctionEnd

; 自启孤儿兜底清扫（第二十九批 C，同 ISS usPostUninstall）：关自启
; 走 runtime python 的 autostart disable，runtime 缺失/被杀毒隔离/
; 禁用失败时 HKCU Run 的 JarvisAIOS 仍指向已删程序树，每次登录
; 报错。产品入口尝试后仍在、且命令确实指向本安装目录（带引号或
; 不带）时才删该值；指向别处（另一份副本）绝不动。
Function un.JarvisCleanAutostartOrphan
  ReadRegStr $R0 HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "JarvisAIOS"
  ${If} $R0 == ""
    Return
  ${EndIf}
  StrLen $R1 $INSTDIR
  StrCpy $R2 $R0 $R1
  StrCpy $R3 $R0 1 $R1
  ${If} $R2 == $INSTDIR
  ${AndIf} $R3 == "\"
    ClearErrors
    DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "JarvisAIOS"
    IfErrors 0 +2
      StrCpy $JarvisUninstallRegDeleteFailed 1
    ${IfNot} ${Errors}
      DetailPrint "已清理指向本安装目录的自启残留 JarvisAIOS。"
    ${EndIf}
    ClearErrors
    Return
  ${EndIf}
  StrCpy $R2 $R0 1
  ${If} $R2 == '"'
    StrCpy $R2 $R0 $R1 1
    IntOp $R1 $R1 + 1
    StrCpy $R3 $R0 1 $R1
    ${If} $R2 == $INSTDIR
    ${AndIf} $R3 == "\"
      ClearErrors
      DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "JarvisAIOS"
      IfErrors 0 +2
        StrCpy $JarvisUninstallRegDeleteFailed 1
      ${IfNot} ${Errors}
        DetailPrint "已清理指向本安装目录的自启残留 JarvisAIOS。"
      ${EndIf}
      ClearErrors
    ${EndIf}
  ${EndIf}
FunctionEnd

; 已知快捷方式删除集（第七十批 C 抽宏）：桌面两名（PS1 名 +
; ISS 自有 AppName 名，第五十九批 C）+ 开始菜单顶层 + 组已知
; 集逐个删，不整组递归删，用户自加件保留，组目录空了才删。
; $DESKTOP/$SMPROGRAMS 随 shell 上下文解析，卸载段在 current
; 与 all 两上下文各执行一遍，覆盖用户+公共双位置。
!macro JarvisDeleteKnownLinks
  Delete "$DESKTOP\Jarvis.lnk"
  Delete "$DESKTOP\Jarvis · 贾维斯.lnk"
  Delete "$SMPROGRAMS\Jarvis.lnk"
  Delete "$SMPROGRAMS\Jarvis\Jarvis.lnk"
  Delete "$SMPROGRAMS\Jarvis\使用说明.lnk"
  Delete "$SMPROGRAMS\Jarvis\许可证与合规材料（离线）.lnk"
  Delete "$SMPROGRAMS\Jarvis\收集诊断信息（离线）.lnk"
  Delete "$SMPROGRAMS\Jarvis\测试证书工具（安装信任）.lnk"
  Delete "$SMPROGRAMS\Jarvis\测试证书工具（移除信任）.lnk"
  Delete "$SMPROGRAMS\Jarvis\卸载 Jarvis.lnk"
  Delete "$SMPROGRAMS\Jarvis\Jarvis · 贾维斯.lnk"
  Delete "$SMPROGRAMS\Jarvis\卸载 Jarvis · 贾维斯.lnk"
  RMDir "$SMPROGRAMS\Jarvis"
  ; 删后复核（第一百零二批 C，同 ISS 残留清单与 zip 指引复核门）：
  ; 此前十二处 Delete 后不复核，已知链被锁/无权限（all 上下文
  ; 公共位置）残留时卸载仍报成功、退出码 0，死链指向已删程序
  ; 树。任一残留即显性警告+非零退出；静默卸载不弹框、只记日志。
  ; 宏在 current/all 双上下文各执行一遍，双位置同覆盖。
  ${If} ${FileExists} "$DESKTOP\Jarvis.lnk"
  ${OrIf} ${FileExists} "$DESKTOP\Jarvis · 贾维斯.lnk"
  ${OrIf} ${FileExists} "$SMPROGRAMS\Jarvis.lnk"
  ${OrIf} ${FileExists} "$SMPROGRAMS\Jarvis\Jarvis.lnk"
  ${OrIf} ${FileExists} "$SMPROGRAMS\Jarvis\使用说明.lnk"
  ${OrIf} ${FileExists} "$SMPROGRAMS\Jarvis\许可证与合规材料（离线）.lnk"
  ${OrIf} ${FileExists} "$SMPROGRAMS\Jarvis\收集诊断信息（离线）.lnk"
  ${OrIf} ${FileExists} "$SMPROGRAMS\Jarvis\测试证书工具（安装信任）.lnk"
  ${OrIf} ${FileExists} "$SMPROGRAMS\Jarvis\测试证书工具（移除信任）.lnk"
  ${OrIf} ${FileExists} "$SMPROGRAMS\Jarvis\卸载 Jarvis.lnk"
  ${OrIf} ${FileExists} "$SMPROGRAMS\Jarvis\Jarvis · 贾维斯.lnk"
  ${OrIf} ${FileExists} "$SMPROGRAMS\Jarvis\卸载 Jarvis · 贾维斯.lnk"
    DetailPrint "警告：快捷方式未能完全删除，仍有残留：$DESKTOP / $SMPROGRAMS（Jarvis.lnk / Jarvis · 贾维斯.lnk / Jarvis 组已知链）"
    ${IfNot} ${Silent}
      MessageBox MB_ICONSTOP "快捷方式未能完全删除，仍有残留：$\r$\n$DESKTOP$\r$\n$SMPROGRAMS$\r$\n（Jarvis.lnk / Jarvis · 贾维斯.lnk / Jarvis 组已知链）$\r$\n$\r$\n死链仍指向已删程序目录，切勿以为已清除。请重启电脑后手动删除以上快捷方式。"
    ${EndIf}
    SetErrorLevel 1
  ${EndIf}
  ; 空组目录删后复核（第一百一十八批 C，同 ISS usPostUninstall
  ; 空组再删登记残留与 zip 手动卸载指引删空组文件夹口径；
  ; 117C 只修安装期）：此前 RMDir 组目录后只复核已知链，链
  ; 删净但空组目录被锁/无权限（all 上下文公共位置）时空
  ; Jarvis 组残留开始菜单而卸载报成功、退出码 0。FindFirst
  ; 查组目录内容：只剩 . 与 .. 即仍空的残留组目录，显性
  ; 警告+非零退出（静默不弹框只记日志）；非空（已知链残留
  ; 已在上警告，或用户自加件保留）不重复误报；组目录已删
  ; 时 FindFirst 无结果、不误报。宏双上下文各执行一遍。
  StrCpy $R6 0
  StrCpy $R7 0
  FindFirst $R9 $R8 "$SMPROGRAMS\Jarvis\*.*"
  ${DoWhile} $R8 != ""
    ${If} $R8 == "."
      StrCpy $R6 1
    ${ElseIf} $R8 != ".."
      StrCpy $R7 1
      ${Break}
    ${EndIf}
    FindNext $R9 $R8
  ${Loop}
  ${If} $R6 == 1
  ${OrIf} $R7 == 1
    FindClose $R9
  ${EndIf}
  ClearErrors
  ${If} $R6 == 1
  ${AndIf} $R7 == 0
    DetailPrint "警告：空的 Jarvis 组目录未能删除，仍有残留：$SMPROGRAMS\Jarvis"
    ${IfNot} ${Silent}
      MessageBox MB_ICONSTOP "空的 Jarvis 组目录未能删除，仍有残留：$\r$\n$SMPROGRAMS\Jarvis$\r$\n$\r$\n快捷方式已删净，只剩空组目录，切勿以为已清除。请重启电脑后手动删除该空文件夹。"
    ${EndIf}
    SetErrorLevel 1
  ${EndIf}
!macroend

; 卸载删数据询问（第九十五批 C，同 ISS usPostUninstall 与
; BEFORE-INSTALL 承诺）：此前只有 ISS 面问「是否同时删除数据」
; （默认否、连续两次确认、静默保留），本面卸载静默保留且从不
; 询问，想干净移除账号库/JWT 与模型主密钥/Key 密文的用户无
; 受支持路径。数据目录复用 un.JarvisCleanDataTraces 已解析的
; 本副本自有目录（注册表优先、marker 兜底，删程序树前读好）；
; 归属未解析/静默/目录不存在一律不问、保留。护栏防篡改
; marker 把递归删指向程序树、系统/用户根或程序树父目录。
Function un.JarvisOfferDeleteData
  ${If} ${Silent}
    Return
  ${EndIf}
  ${If} $JarvisDataDir == ""
    Return
  ${EndIf}
  StrLen $R0 $JarvisDataDir
  ${If} $R0 <= 3
    Return
  ${EndIf}
  ; 去尾随反斜杠再比护栏（登记值可能带尾斜杠，盘根已挡）。
  StrCpy $R1 $JarvisDataDir 1 -1
  ${If} $R1 == "\"
    IntOp $R0 $R0 - 1
    StrCpy $JarvisDataDir $JarvisDataDir $R0
  ${EndIf}
  ; 设备命名空间别名同拒（第一百三十五批 C，同 ISS
  ; IsDangerousDedicatedDir/IsDeviceNamespaceDir 卸载候选
  ; 剔除与 zip PS1 Assert-SafeDedicatedDir 预检，安装期
  ; /DATA= 经 PS1 预检同享）：133C 拒共享根本身、134C 拒
  ; 管理共享，但 Win32 设备命名空间前缀是同一别名的另一
  ; 拼写——主机是本机时设备前缀加 UNC 加 localhost 加 C$
  ; 加 Windows 即本地系统树、设备前缀加盘符加 Users 加
  ; 用户即用户根、Volume GUID 形式同理，反斜杠计数超过 3、
  ; 共享段是问号或点段（永不为 ADMIN$ 或盘符$）、95C
  ; 精确根集全认不出。安装期此前只靠名字预检顺带拒绝
  ; （问号非法字符、点段），本护栏本身不认此别名，登记
  ; /marker 指设备前缀时此前照常询问并 RMDir /r 别名树。
  ; 前四字符为设备命名空间前缀即不问、保留；普通盘符
  ; 目录与专用共享子目录照常询问。
  StrCpy $R1 $JarvisDataDir 4
  ${If} $R1 == "\\?\"
  ${OrIf} $R1 == "\\.\"
    Return
  ${EndIf}
  ; 尾点/尾空格段同拒（第一百三十六批 C，同 ISS
  ; IsDangerousDedicatedDir/HasTrailingDotOrSpaceSegment 卸载
  ; 候选剔除与 zip PS1 Assert-SafeDedicatedDir 预检，安装期
  ; /DATA= 经 PS1 预检同享）：段尾点/尾空格被 Win32 规范化
  ; 静默剥除，用户根/Windows 加尾点或尾空格即整棵树的别名
  ; 拼写，95C 精确根集全认不出。安装期此前只靠名字预检顺
  ; 带拒绝，本护栏本身不认此别名，登记/marker 指尾点尾空
  ; 格拼写时此前照常询问并 RMDir /r 别名树。全串扫描段尾
  ; 点/空格（含尾随）即不问、保留；段内点/空格合法名与专
  ; 用共享子目录照常询问。
  StrLen $R6 $JarvisDataDir
  IntOp $R6 $R6 - 2
  ${For} $R3 0 $R6
    StrCpy $R4 $JarvisDataDir 2 $R3
    ${If} $R4 == ".\"
    ${OrIf} $R4 == " \"
      Return
    ${EndIf}
  ${Next}
  StrCpy $R4 $JarvisDataDir 1 -1
  ${If} $R4 == "."
  ${OrIf} $R4 == " "
    Return
  ${EndIf}
  ; 8.3 短名别名段同拒（第一百三十七批 C，同 ISS
  ; IsDangerousDedicatedDir/HasShortNameSegment 卸载候选剔除
  ; 与 zip PS1 Assert-SafeDedicatedDir 预检，安装期 /DATA=
  ; 经 PS1 预检同享）：短名是系统/用户根的别名拼写，95C
  ; 精确根集全认不出，登记/marker 指短名拼写时此前照常询
  ; 问并 RMDir /r 别名树。全串扫描别名形段即不问、保留；
  ; 非别名形合法名与专用共享子目录照常询问。
  !insertmacro JarvisRejectShortNameSegment $JarvisDataDir ""
  ; UNC 共享根同拒（第一百三十三批 C，同 ISS
  ; IsDangerousDedicatedDir/IsUncShareRoot 卸载候选剔除与
  ; zip PS1 Assert-SafeDedicatedDir 预检，安装期 /DATA=
  ; 经 PS1 预检同享）：126C 放行 UNC 子目录数据，但共享
  ; 根本身 \\nas\share 是盘根的 UNC 等价物，95C 精确根集
  ; 只列本地根——登记/marker 指共享根时此前照常询问并
  ; RMDir /r 整共享，连带删无关文件。反斜杠总数不超过 3
  ; （裸 \\nas 与 \\nas\share）即不问、保留；共享根之下
  ; 至少一层的专用目录照常询问。
  StrCpy $R1 $JarvisDataDir 2
  ${If} $R1 == "\\"
    StrLen $R0 $JarvisDataDir
    IntOp $R0 $R0 - 1
    StrCpy $R2 0
    StrCpy $R5 ""
    ${For} $R3 0 $R0
      StrCpy $R4 $JarvisDataDir 1 $R3
      ${If} $R4 == "\"
        IntOp $R2 $R2 + 1
        ; 连续反斜杠空段不得绕计数（129C 同口径）：双斜杠
        ; 共享根计数虚增过 3 仍是共享根本身，同不问保留。
        ${If} $R3 >= 2
        ${AndIf} $R5 == "\"
          Return
        ${EndIf}
      ${EndIf}
      StrCpy $R5 $R4
    ${Next}
    ${If} $R2 <= 3
      Return
    ${EndIf}
  ${EndIf}
  ; UNC 管理共享同拒（第一百三十四批 C，同 ISS
  ; IsDangerousDedicatedDir/IsUncAdminShare 卸载候选剔除与
  ; zip PS1 Assert-SafeDedicatedDir 预检，安装期 /DATA=
  ; 经 PS1 预检同享）：133C 拒共享根本身、95C 精确根集只列
  ; 本地根，但管理共享是整盘别名——主机是本机时
  ; \\localhost\C$\Windows\JarvisData 即本地系统树、
  ; \\localhost\D$\Jarvis\data 更嵌进程序目录，登记/marker
  ; 指管理共享下时此前照常询问并 RMDir /r 该树。ADMIN$ 是
  ; Windows 目录本身的同类别名。取共享段（第三与第四反斜杠
  ; 之间）为盘符$ 或 ADMIN$ 即不问、保留；专用共享子目录
  ; （\\nas\share\JarvisData）照常询问。
  StrCpy $R1 $JarvisDataDir 2
  ${If} $R1 == "\\"
    StrLen $R0 $JarvisDataDir
    IntOp $R0 $R0 - 1
    StrCpy $R2 0
    StrCpy $R5 ""
    StrCpy $R6 0
    ${For} $R3 0 $R0
      StrCpy $R4 $JarvisDataDir 1 $R3
      ${If} $R4 == "\"
        IntOp $R2 $R2 + 1
        ${If} $R2 == 3
          IntOp $R6 $R3 + 1
        ${EndIf}
        ${If} $R2 == 4
          IntOp $R7 $R3 - $R6
          StrCpy $R5 $JarvisDataDir $R7 $R6
        ${EndIf}
      ${EndIf}
    ${Next}
    ${If} $R5 == ""
      StrLen $R7 $JarvisDataDir
      IntOp $R7 $R7 - $R6
      StrCpy $R5 $JarvisDataDir $R7 $R6
    ${EndIf}
    ${If} $R5 == "ADMIN$$"
      Return
    ${EndIf}
    StrLen $R7 $R5
    ${If} $R7 == 2
      StrCpy $R4 $R5 1 1
      ${If} $R4 == "$$"
        StrCpy $R4 $R5 1
        StrCpy $R8 "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        ${For} $R3 0 25
          StrCpy $R9 $R8 1 $R3
          ${If} $R4 == $R9
            Return
          ${EndIf}
        ${Next}
      ${EndIf}
    ${EndIf}
  ${EndIf}
  ${IfNot} ${FileExists} "$JarvisDataDir\*.*"
    Return
  ${EndIf}
  ; 共享系统根精确同拒（第一百三十八批 C）：登记/marker 指
  ; ProgramData/profiles 根/Public 本身时不问、保留，不把
  ; 整棵共享树摆到 RMDir /r 确认前；专用子目录照常询问。
  !insertmacro JarvisRejectSharedRootExact $JarvisDataDir ""
  ${If} $JarvisDataDir == $INSTDIR
  ${OrIf} $JarvisDataDir == "$INSTDIR\"
  ${OrIf} $JarvisDataDir == $WINDIR
  ${OrIf} $JarvisDataDir == $SYSDIR
  ${OrIf} $JarvisDataDir == $PROGRAMFILES
  ${OrIf} $JarvisDataDir == $PROGRAMFILES64
  ${OrIf} $JarvisDataDir == $PROFILE
  ${OrIf} $JarvisDataDir == $DOCUMENTS
  ${OrIf} $JarvisDataDir == $DESKTOP
  ${OrIf} $JarvisDataDir == $LOCALAPPDATA
  ${OrIf} $JarvisDataDir == $APPDATA
  ${OrIf} $JarvisDataDir == $TEMP
    Return
  ${EndIf}
  ; 数据目录是程序树父目录（或反之嵌套）同样不问：安装护栏
  ; 本就拒绝互为子目录，出现即登记/marker 已被篡改。
  StrLen $R0 $JarvisDataDir
  StrCpy $R1 $INSTDIR $R0
  StrCpy $R2 $INSTDIR 1 $R0
  ${If} $R1 == $JarvisDataDir
  ${AndIf} $R2 == "\"
    Return
  ${EndIf}
  StrLen $R0 $INSTDIR
  StrCpy $R1 $JarvisDataDir $R0
  StrCpy $R2 $JarvisDataDir 1 $R0
  ${If} $R1 == $INSTDIR
  ${AndIf} $R2 == "\"
    Return
  ${EndIf}
  MessageBox MB_YESNO|MB_ICONEXCLAMATION|MB_DEFBUTTON2 "是否同时删除数据目录？$\r$\n$\r$\n$JarvisDataDir$\r$\n$\r$\n里面可能有：账号库/会话库/模型库、JWT 签名密钥、模型主密钥、账号口令校验材料、模型 Key 密文、对话历史与审计记录。$\r$\n$\r$\n选择「否」= 全部保留，以后重装可直接继续使用（仍需重装后重新登录）。$\r$\n选择「是」= 进入二次确认，确认后永久删除，无法恢复。" IDYES jarvis_data_second_confirm
  Return
  jarvis_data_second_confirm:
  MessageBox MB_YESNO|MB_ICONSTOP|MB_DEFBUTTON2 "二次确认：将永久删除数据目录，且无法恢复。$\r$\n$\r$\n$JarvisDataDir$\r$\n$\r$\n确定要删除吗？" IDYES jarvis_data_delete
  Return
  jarvis_data_delete:
  RMDir /r "$JarvisDataDir"
  ; 删后复核（第九十七批 C）：RMDir /r 撞锁文件只留残骸不报错，
  ; 此前无条件打印「已删除」，JWT 签名密钥/模型主密钥/Key 密文
  ; 残留之上用户以为秘密已清除。目录仍在即显性警告+非零退出，
  ; 成功文案只在确已消失时打印（同 ISS/zip 指引复核口径）。
  ${If} ${FileExists} "$JarvisDataDir\*.*"
    DetailPrint "警告：数据目录未能完全删除，仍有残留：$JarvisDataDir"
    MessageBox MB_ICONSTOP "数据目录未能完全删除，仍有残留：$\r$\n$JarvisDataDir$\r$\n$\r$\n里面可能仍有 JWT 签名密钥、模型主密钥与模型 Key 密文，切勿以为已清除。请重启电脑后手动删除该目录。"
    SetErrorLevel 1
    Return
  ${EndIf}
  DetailPrint "已按两次确认删除数据目录：$JarvisDataDir"
FunctionEnd

Section "Uninstall"
  ; 递归删目录前的最后护栏（AUDIT2 A2-04）：先过目录黑名单，再校验
  ; 目录内确有 Jarvis 标志文件；任一不满足即中止卸载、不删任何文件，
  ; 避免 $INSTDIR 被改指/误指时 RMDir /r 删掉无关整树。
  !insertmacro JarvisGuardInstDir "卸载已中止：安装目录 $INSTDIR 是数据目录、盘根、系统目录或用户目录根，拒绝递归删除。$\r$\n未删除任何文件；请人工核对该目录后再手动处理。"
  IfFileExists "$INSTDIR\src\__init__.py" 0 uninstall_guard_fail
  IfFileExists "$INSTDIR\Jarvis.bat" 0 uninstall_guard_fail
  ; 前端标志任一即可（旧安装 console、新安装 ui2；步3 原子批后
  ; 新包不再必备 console，守卫不得把 ui2-only 安装挡在卸载外）。
  IfFileExists "$INSTDIR\ui2-workbench\index.html" uninstall_frontend_ok 0
  IfFileExists "$INSTDIR\console\index.html" 0 uninstall_guard_fail
  uninstall_frontend_ok:
  IfFileExists "$INSTDIR\Uninstall-Jarvis.exe" 0 uninstall_guard_fail
  Goto uninstall_guard_ok
  uninstall_guard_fail:
    MessageBox MB_ICONSTOP "卸载已中止：$INSTDIR 里缺少 Jarvis 标志文件（src\__init__.py / Jarvis.bat / ui2-workbench\index.html（或旧 console\index.html）/ Uninstall-Jarvis.exe），无法确认这是 Jarvis 安装目录。$\r$\n未删除任何文件；请人工核对该目录后再手动删除。"
    Abort
  uninstall_guard_ok:
  StrCpy $JarvisUninstallRegDeleteFailed 0
  SetOutPath "$INSTDIR"
  !insertmacro JarvisStopRunning "卸载已中止：正在运行的贾维斯未能停干净（src.desktop stop 返回 $0），继续删树会留下被锁残骸。$\r$\n未删除任何文件；请先退出托盘图标里的贾维斯，再重新运行卸载。"
  ; 停服后关自启、移除自有测试证书（第二十四批 C，同 ISS [UninstallRun]
  ; 顺序 stop → autostart disable → cert remove）：不关自启，卸载后登录
  ; 自启仍指向已删的 runtime\pythonw.exe；证书只删工具自己装入的
  ; （所有权记录判定，无记录不动）。关自启失败不阻断（其后有
  ; 自启孤儿兜底清扫）；移除证书失败中止卸载（第九十九批 C，
  ; 同 ISS InitializeUninstall 证书校验）：此前只警告继续删树，
  ; 证书仍被本机信任、移除工具随树被删，卸载仍报成功。
  ${If} ${FileExists} "$INSTDIR\runtime\python.exe"
    nsExec::ExecToLog '"$INSTDIR\runtime\python.exe" -m src.desktop autostart disable --root "$INSTDIR"'
    Pop $0
    ${If} $0 != 0
      DetailPrint "警告：关闭自启失败（src.desktop autostart disable 返回 $0），卸载继续；如登录仍自启贾维斯，请在任务管理器启动项里禁用。"
    ${EndIf}
  ${EndIf}
  ${If} ${FileExists} "$INSTDIR\signing\trust-jarvis-signing.ps1"
  ${AndIf} ${FileExists} "$INSTDIR\signing\Jarvis-CodeSigning.cer"
    nsExec::ExecToLog 'powershell -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\signing\trust-jarvis-signing.ps1" -Action Remove -Yes'
    Pop $0
    ${If} $0 != 0
      DetailPrint "卸载已中止：移除自有测试证书失败（trust-jarvis-signing.ps1 返回 $0），证书可能仍被本机信任。未删除任何文件。"
      ${IfNot} ${Silent}
        MessageBox MB_ICONSTOP "卸载已中止：移除自有测试证书失败（trust-jarvis-signing.ps1 返回 $0），证书可能仍被本机信任。$\r$\n未删除任何文件；请先运行程序目录 signing 下的「移除测试证书.cmd」确认移除成功，再重新运行卸载。"
      ${EndIf}
      Abort
    ${EndIf}
  ${EndIf}
  ; 自启孤儿兜底清扫（第二十九批 C）：autostart disable 尝试之后、
  ; 删树之前，只删命令指向本安装目录的 Run 值。
  Call un.JarvisCleanAutostartOrphan
  ; 停服后清自有数据目录运行痕迹（第二十七批 C，同 ISS 顺序），
  ; 数据本体保留；须在删程序树（data-dir.txt marker）之前。
  Call un.JarvisCleanDataTraces
  SetOutPath "$TEMP"
  ; 已知链双 shell 上下文同删（第七十批 C，同 ISS 双位置口径）：
  ; ISS 全机装的链在公共桌面/公共开始菜单，本面默认 current
  ; 上下文只删用户位置，全机装后 NSI 卸载即留公共孤儿链。
  ; current 与 all 各删同一已知集，删完恢复 current（后续
  ; 注册表/数据痕迹口径按当前用户）。组目录 RMDir 空才删。
  !insertmacro JarvisDeleteKnownLinks
  SetShellVarContext all
  !insertmacro JarvisDeleteKnownLinks
  SetShellVarContext current
  ; ISS 面写入的 HKCU 升级环境值随卸载删除（同 ISS uninsdeletevalue）；
  ; 只删这三个自有值名，不动用户其它环境变量。删后显性化（第一百
  ; 一十批 C，108C 遗留，同 ISS usPostUninstall 复核）：此前三处裸
  ; DeleteRegValue 返回值全丢弃，注册表 ACL/策略拒绝时旧备份根/
  ; 旧信任锚仍生效、新进程继续继承、重装可能静默指向旧渠道而
  ; 卸载报成功。只跟踪存在的值（缺值删置错误标志会误报），失败
  ; 置 107C 汇总标志，段尾警告+非零退出。
  ClearErrors
  ReadRegStr $R0 HKCU "Environment" "JARVIS_UPGRADE_BACKUP_ROOT"
  ${IfNot} ${Errors}
    ClearErrors
    DeleteRegValue HKCU "Environment" "JARVIS_UPGRADE_BACKUP_ROOT"
    IfErrors 0 +2
      StrCpy $JarvisUninstallRegDeleteFailed 1
    ClearErrors
  ${EndIf}
  ClearErrors
  ReadRegStr $R0 HKCU "Environment" "JARVIS_UPGRADE_PUBLIC_KEY"
  ${IfNot} ${Errors}
    ClearErrors
    DeleteRegValue HKCU "Environment" "JARVIS_UPGRADE_PUBLIC_KEY"
    IfErrors 0 +2
      StrCpy $JarvisUninstallRegDeleteFailed 1
    ClearErrors
  ${EndIf}
  ClearErrors
  ReadRegStr $R0 HKCU "Environment" "JARVIS_UPGRADE_MANIFEST_URL"
  ${IfNot} ${Errors}
    ClearErrors
    DeleteRegValue HKCU "Environment" "JARVIS_UPGRADE_MANIFEST_URL"
    IfErrors 0 +2
      StrCpy $JarvisUninstallRegDeleteFailed 1
    ClearErrors
  ${EndIf}
  ClearErrors
  ; 删值后广播环境变更（第六十四批 C，同 ISS ChangesEnvironment=yes
  ; 卸载广播与 PS1 SetEnvironmentVariable User 目标写入/删除广播）：
  ; 此前裸 DeleteRegValue 不广播，Explorer 与已运行进程的环境块里
  ; JARVIS_UPGRADE_*（陈旧备份根/信任锚公钥/清单地址）留到注销才
  ; 清，卸载后从 Explorer 拉起的进程仍继承旧信任锚。/TIMEOUT 防
  ; 某个顶层窗口挂死拖住卸载器。
  SendMessage ${HWND_BROADCAST} ${WM_SETTINGCHANGE} 0 "STR:Environment" /TIMEOUT=5000
  ; 登记只删指向本目录的（第二十五批 C）：登记指向别处说明那是另一份
  ; 副本/残留的入口，删掉会让它变孤儿。HKCU InstallDir 是 zip/ISS 面
  ; 登记，指向本目录时随卸载清掉，不留指向已删目录的残留登记。
  ReadRegStr $R0 HKCU "Software\LIUHAO GLOBAL\Jarvis" "InstallDir"
  ${If} $R0 == $INSTDIR
  ${OrIf} $R0 == "$INSTDIR\"
    ClearErrors
    DeleteRegValue HKCU "Software\LIUHAO GLOBAL\Jarvis" "InstallDir"
    IfErrors 0 +2
      StrCpy $JarvisUninstallRegDeleteFailed 1
    ClearErrors
    DeleteRegValue HKCU "Software\LIUHAO GLOBAL\Jarvis" "Version"
    DeleteRegValue HKCU "Software\LIUHAO GLOBAL\Jarvis" "DataDir"
    ClearErrors
  ${EndIf}
  ; HKLM 卸载键同 ISS/39C 口径（第四十批 C）：InstallLocation 指向
  ; 本目录才整键删。空 InstallLocation 不是本副本证据——残留
  ; UninstallString 可能指向另一份副本，此前空值即整键删会把它
  ; 整份抹掉；旧版无 InstallLocation 的本面登记以 UninstallString
  ; 指向本目录卸载器为据照删。
  ReadRegStr $R0 HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "InstallLocation"
  ${If} $R0 == $INSTDIR
  ${OrIf} $R0 == "$INSTDIR\"
    ClearErrors
    DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis"
    IfErrors 0 +2
      StrCpy $JarvisUninstallRegDeleteFailed 1
    ClearErrors
  ${ElseIf} $R0 == ""
    ReadRegStr $R1 HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "UninstallString"
    ${If} $R1 == '"$INSTDIR\Uninstall-Jarvis.exe"'
    ${OrIf} $R1 == "$INSTDIR\Uninstall-Jarvis.exe"
      ClearErrors
      DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis"
      IfErrors 0 +2
        StrCpy $JarvisUninstallRegDeleteFailed 1
      ClearErrors
    ${EndIf}
  ${EndIf}
  ; ISS 卸载键指向本目录时随卸载清掉（同目录换面升级后卸载不留
  ; 孤儿入口）；指向别处绝不动。空 InstallLocation 同 40C/41C
  ; 口径（第四十二批 C）：旧登记无 InstallLocation 时以
  ; UninstallString 指向本目录 ISS 卸载器 unins000.exe 为据
  ; 才删，空值本身不是本副本证据。
  ReadRegStr $R0 HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1" "InstallLocation"
  ${If} $R0 == $INSTDIR
  ${OrIf} $R0 == "$INSTDIR\"
    ClearErrors
    DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1"
    IfErrors 0 +2
      StrCpy $JarvisUninstallRegDeleteFailed 1
    ClearErrors
  ${ElseIf} $R0 == ""
    ReadRegStr $R1 HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1" "UninstallString"
    ${If} $R1 == '"$INSTDIR\unins000.exe"'
    ${OrIf} $R1 == "$INSTDIR\unins000.exe"
      ClearErrors
      DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1"
      IfErrors 0 +2
        StrCpy $JarvisUninstallRegDeleteFailed 1
      ClearErrors
    ${EndIf}
  ${EndIf}
  ReadRegStr $R0 HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1" "InstallLocation"
  ${If} $R0 == $INSTDIR
  ${OrIf} $R0 == "$INSTDIR\"
    ClearErrors
    DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1"
    IfErrors 0 +2
      StrCpy $JarvisUninstallRegDeleteFailed 1
    ClearErrors
  ${ElseIf} $R0 == ""
    ReadRegStr $R1 HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1" "UninstallString"
    ${If} $R1 == '"$INSTDIR\unins000.exe"'
    ${OrIf} $R1 == "$INSTDIR\unins000.exe"
      ClearErrors
      DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1"
      IfErrors 0 +2
        StrCpy $JarvisUninstallRegDeleteFailed 1
      ClearErrors
    ${EndIf}
  ${EndIf}
  ; HKLM LIUHAO 登记同 HKCU/ISS 口径（第三十九批 C）：InstallDir
  ; 指向本目录才删三值。空 InstallDir 不是本副本证据——残留
  ; DataDir/Version 可能是另一份副本的残缺登记，此前空值即整键
  ; DeleteRegKey 会把它整份抹掉。
  ReadRegStr $R0 HKLM "Software\LIUHAO GLOBAL\Jarvis" "InstallDir"
  ${If} $R0 == $INSTDIR
  ${OrIf} $R0 == "$INSTDIR\"
    ClearErrors
    DeleteRegValue HKLM "Software\LIUHAO GLOBAL\Jarvis" "InstallDir"
    IfErrors 0 +2
      StrCpy $JarvisUninstallRegDeleteFailed 1
    ClearErrors
    DeleteRegValue HKLM "Software\LIUHAO GLOBAL\Jarvis" "Version"
    DeleteRegValue HKLM "Software\LIUHAO GLOBAL\Jarvis" "DataDir"
    ClearErrors
  ${EndIf}
  ; 旧 32 位视图登记同清（第七十七批 C）：旧 NSI 装的卸载项与
  ; HKLM LIUHAO 登记在 WOW6432Node，只清原生视图会留孤儿入口
  ; 指向已删目录。只删指向本目录的（空 InstallLocation 以
  ; UninstallString 指向本目录卸载器为据，同 40C 口径），清完
  ; 恢复 64 位视图。
  SetRegView 32
  ReadRegStr $R0 HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "InstallLocation"
  ${If} $R0 == $INSTDIR
  ${OrIf} $R0 == "$INSTDIR\"
    ClearErrors
    DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis"
    IfErrors 0 +2
      StrCpy $JarvisUninstallRegDeleteFailed 1
    ClearErrors
  ${ElseIf} $R0 == ""
    ReadRegStr $R1 HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "UninstallString"
    ${If} $R1 == '"$INSTDIR\Uninstall-Jarvis.exe"'
    ${OrIf} $R1 == "$INSTDIR\Uninstall-Jarvis.exe"
      ClearErrors
      DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis"
      IfErrors 0 +2
        StrCpy $JarvisUninstallRegDeleteFailed 1
      ClearErrors
    ${EndIf}
  ${EndIf}
  ReadRegStr $R0 HKLM "Software\LIUHAO GLOBAL\Jarvis" "InstallDir"
  ${If} $R0 == $INSTDIR
  ${OrIf} $R0 == "$INSTDIR\"
    ClearErrors
    DeleteRegValue HKLM "Software\LIUHAO GLOBAL\Jarvis" "InstallDir"
    IfErrors 0 +2
      StrCpy $JarvisUninstallRegDeleteFailed 1
    ClearErrors
    DeleteRegValue HKLM "Software\LIUHAO GLOBAL\Jarvis" "Version"
    DeleteRegValue HKLM "Software\LIUHAO GLOBAL\Jarvis" "DataDir"
    ClearErrors
  ${EndIf}
  SetRegView 64
  ; 整树删同时带走 ISS 面卸载器 unins000.exe/.dat（第六十批 C
  ; 对称口径）：ISS 卸载删 NSI 面 Uninstall-Jarvis.exe 见其
  ; [UninstallDelete]，换面覆盖后卸载不留对方卸载器孤儿。
  RMDir /r "$INSTDIR"
  ; 程序树删后复核（第九十八批 C，同 ISS UninstallResidue 残留
  ; 清单告知与 zip 指引复核；第一百一十九批 C 补 ISS 面程序
  ; 目录顶层扫描，清单外运行残留同列告知，三面同口径）：
  ; RMDir /r 撞锁文件只留残骸不报错，
  ; 而快捷方式与注册表登记在此之前已删，残留（runtime/signing/
  ; data-dir.txt）成无入口孤儿，此前卸载仍报成功、退出码 0。
  ; 目录仍在即显性警告+非零退出；静默卸载不弹框、只记日志。
  ${If} ${FileExists} "$INSTDIR\*.*"
    DetailPrint "警告：程序目录未能完全删除，仍有残留：$INSTDIR"
    ${IfNot} ${Silent}
      MessageBox MB_ICONSTOP "程序目录未能完全删除，仍有残留：$\r$\n$INSTDIR$\r$\n$\r$\n里面可能仍有运行文件与签名工具，切勿以为已卸载干净。请重启电脑后手动删除该目录。"
    ${EndIf}
    SetErrorLevel 1
  ${EndIf}
  ; 卸载登记残留汇总（第一百零七批 C）：哨兵删除任一失败即显性
  ; 警告+非零退出（同程序树/快捷方式残留口径），静默不弹框只记
  ; 日志；登记不会重启自清，须手动删除，孤儿入口指向已删目录。
  ${If} $JarvisUninstallRegDeleteFailed == 1
    DetailPrint "警告：以下注册表登记未能删除，应用和功能可能仍显示指向已删目录的孤儿入口，自启残留可能每次登录报错，升级环境残留（HKCU Environment 的 JARVIS_UPGRADE_BACKUP_ROOT/JARVIS_UPGRADE_PUBLIC_KEY/JARVIS_UPGRADE_MANIFEST_URL）的旧备份根/旧信任锚仍生效、新进程仍会继承；切勿以为已清除，请手动删除指向 $INSTDIR 的 Jarvis 登记（HKCU/HKLM LIUHAO GLOBAL\\Jarvis、Uninstall\\Jarvis、_is1 卸载键、旧 32 位视图同名登记、HKCU Run 的 JarvisAIOS 与 HKCU Environment 的 JARVIS_UPGRADE_* 三值）。"
    ${IfNot} ${Silent}
      MessageBox MB_ICONSTOP "警告：以下注册表登记未能删除：$\r$\n指向 $INSTDIR 的 Jarvis 登记（HKCU/HKLM LIUHAO GLOBAL\\Jarvis、Uninstall\\Jarvis、_is1 卸载键、旧 32 位视图同名登记、HKCU Run 的 JarvisAIOS 与 HKCU Environment 的 JARVIS_UPGRADE_* 三值）$\r$\n$\r$\n应用和功能可能仍显示指向已删目录的孤儿入口，自启残留可能每次登录报错，升级环境残留的旧备份根/旧信任锚仍生效、新进程仍会继承；切勿以为已清除，请手动删除以上登记。"
    ${EndIf}
    SetErrorLevel 1
  ${EndIf}
  ; 数据目录默认保留（第九十五批 C）：交互卸载在此询问是否
  ; 同时删除（默认否、两次确认），静默卸载直接保留，同 ISS。
  Call un.JarvisOfferDeleteData
SectionEnd
