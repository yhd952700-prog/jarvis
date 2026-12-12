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
; .onInit 手动校验（三件齐全才沿用）；.onVerifyInstDir 拦截 D:\JarvisData；
; 解压后按 diagnostics.py _INSTALL_REQUIRED_ENTRIES 逐项核对，缺失即中止。
; 本文件除顶端 !define VERSION 外不再有任何写死的版本号：其余版本字串
; （Name/OutFile/VI*/图标路径/解压路径/注册表）全部用 ${VERSION} 派生。
; 哈希校验（2026-12-08）：解压后先核 install-manifest.json 在位；逐项 SHA256
; 比对由 Install-Jarvis.ps1 -SkipCopy 执行（NSIS 无原生 SHA256）。
; 可重现打包（Phase 3 repro 线）：makensis 可用 -DVERSION=x.y.z 覆盖版本；
; payload 目录即 ../dist/Jarvis-${VERSION}（由构建脚本组装，Linux 上只做交叉编译，
; 安装树组装在 Windows 构建机完成）。不要再手改文件里的版本字串。

!ifndef VERSION
  !define VERSION "1.0.0"
!endif

!include "MUI2.nsh"
!include "LogicLib.nsh"

Name "Jarvis ${VERSION}"
OutFile "../dist/Jarvis-${VERSION}-Setup.exe"
InstallDir "D:\Jarvis"
RequestExecutionLevel admin
SetCompressor zlib
ShowInstDetails show
ShowUninstDetails show

VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "Jarvis"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "CompanyName" "LIUHAO GLOBAL"
VIAddVersionKey "FileDescription" "Jarvis ${VERSION} 安装器"
VIAddVersionKey "LegalCopyright" "LIUHAO GLOBAL"
VIAddVersionKey "FileVersion" "${VERSION}.0"

!define MUI_ABORTWARNING
!define MUI_ICON "../dist/Jarvis-${VERSION}/assets/jarvis.ico"
!define MUI_UNICON "../dist/Jarvis-${VERSION}/assets/jarvis.ico"
!define MUI_WELCOMEPAGE_TITLE "安装 Jarvis ${VERSION}"
!define MUI_WELCOMEPAGE_TEXT "将把 Jarvis（贾维斯）装到你的电脑上。$\r$\n$\r$\n安装完成后首次启动会弹出设置向导：数据目录 → 管理员账号 → 模型（模型 Key 由你自己填，安装器里没有 Key）。"
!define MUI_FINISHPAGE_TITLE "Jarvis ${VERSION} 已安装"
!define MUI_FINISHPAGE_TEXT "安装完成，Jarvis 正在启动。$\r$\n$\r$\n桌面与开始菜单里都有 Jarvis 快捷方式；关窗口后服务驻留托盘继续运行。数据目录默认在 D:\JarvisData，卸载时默认保留。"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"

Function .onInit
  ; 无 D 盘时安装目录回退到 %LOCALAPPDATA%\Programs\Jarvis（与 Install-Jarvis.ps1 同口径）
  System::Call 'kernel32::GetDriveType(t "D:\") i .r0'
  ${If} $0 == 1
    StrCpy $INSTDIR "$LOCALAPPDATA\Programs\Jarvis"
    Return
  ${EndIf}
  ; 注册表旧 InstallDir 只有确为有效安装（三件齐全）时才沿用，否则回退默认 D:\Jarvis。
  ; 0.8.0 真机首装失败的根因之一：InstallDirRegKey 会盲目沿用旧值（包括曾被错装进
  ; 数据目录 D:\JarvisData 的旧值）；不再使用该指令，改手动校验。
  ReadRegStr $R0 HKLM "Software\LIUHAO GLOBAL\Jarvis" "InstallDir"
  ${If} $R0 != ""
    IfFileExists "$R0\src\__init__.py" 0 invalid_old_dir
    IfFileExists "$R0\runtime\pythonw.exe" 0 invalid_old_dir
    IfFileExists "$R0\console\index.html" 0 invalid_old_dir
    StrCpy $INSTDIR $R0
    Return
  ${EndIf}
  invalid_old_dir:
  StrCpy $INSTDIR "D:\Jarvis"
FunctionEnd

Function .onVerifyInstDir
  ; 程序目录绝不能是数据目录（与 Install-Jarvis.ps1 的同名保护同口径）；
  ; 在解压之前拦住，避免程序文件被解进 D:\JarvisData。
  ${If} $INSTDIR == "D:\JarvisData"
    MessageBox MB_ICONSTOP "程序目录不能是数据目录 D:\JarvisData。$\r$\n请选其它目录（默认 D:\Jarvis）；数据目录仍为 D:\JarvisData，不会被删除。"
    Abort
  ${EndIf}
FunctionEnd

Section "Jarvis 程序文件" SecMain
  SetOutPath "$INSTDIR"
  File /r "../dist/Jarvis-${VERSION}/*.*"
  ; REQUIRED-FILES-CHECK-BEGIN（与 src/desktop/diagnostics.py 的 _INSTALL_REQUIRED_ENTRIES 逐项一致；改动须同步四处，见 tests/test_installer_required_files.py）
  IfFileExists "$INSTDIR\src\__init__.py" +2 0
  MessageBox MB_ICONSTOP "安装不完整：缺少 src/__init__.py。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
  Abort
  IfFileExists "$INSTDIR\src\gateway\__init__.py" +2 0
  MessageBox MB_ICONSTOP "安装不完整：缺少 src/gateway/__init__.py。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
  Abort
  IfFileExists "$INSTDIR\src\desktop\__init__.py" +2 0
  MessageBox MB_ICONSTOP "安装不完整：缺少 src/desktop/__init__.py。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
  Abort
  IfFileExists "$INSTDIR\config\logging.yaml" +2 0
  MessageBox MB_ICONSTOP "安装不完整：缺少 config/logging.yaml。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
  Abort
  IfFileExists "$INSTDIR\Jarvis.bat" +2 0
  MessageBox MB_ICONSTOP "安装不完整：缺少 Jarvis.bat。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
  Abort
  IfFileExists "$INSTDIR\runtime\python.exe" +2 0
  MessageBox MB_ICONSTOP "安装不完整：缺少 runtime/python.exe。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
  Abort
  IfFileExists "$INSTDIR\runtime\pythonw.exe" +2 0
  MessageBox MB_ICONSTOP "安装不完整：缺少 runtime/pythonw.exe。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
  Abort
  IfFileExists "$INSTDIR\scripts\jarvis_desktop.py" +2 0
  MessageBox MB_ICONSTOP "安装不完整：缺少 scripts/jarvis_desktop.py。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
  Abort
  IfFileExists "$INSTDIR\console\index.html" +2 0
  MessageBox MB_ICONSTOP "安装不完整：缺少 console/index.html。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
  Abort
  IfFileExists "$INSTDIR\START-HERE.txt" +2 0
  MessageBox MB_ICONSTOP "安装不完整：缺少 START-HERE.txt。$\r$\n请用同一个安装包重新安装；若杀毒软件隔离过文件，先从隔离区恢复。"
  Abort
  ; REQUIRED-FILES-CHECK-END
  ; 随包哈希清单必须在位（缺失 = 安装包不完整，哈希无从比对，显性失败）。
  ; NSIS 无原生 SHA256（不引入第三方 Crypto 插件），逐项哈希比对由下面
  ; 调用的 Install-Jarvis.ps1 -SkipCopy（Test-RequiredFileHashes）执行。
  IfFileExists "$INSTDIR\install-manifest.json" +2 0
  MessageBox MB_ICONSTOP "安装不完整：缺少 install-manifest.json（安装哈希清单）。$\r$\n请用同一个安装包重新安装。"
  Abort
  ; 安装收尾（数据目录、快捷方式、首次启动）与 zip 安装共用 Install-Jarvis.ps1
  nsExec::ExecToLog 'powershell -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\Install-Jarvis.ps1" -SkipCopy'
  Pop $0
  ${If} $0 != 0
    MessageBox MB_ICONSTOP "安装收尾失败（Install-Jarvis.ps1 返回 $0）。程序文件已解压到 $INSTDIR，可以手动双击 Install-Jarvis.bat 重试。"
    Abort
  ${EndIf}
  WriteUninstaller "$INSTDIR\Uninstall-Jarvis.exe"
  WriteRegStr HKLM "Software\LIUHAO GLOBAL\Jarvis" "InstallDir" "$INSTDIR"
  WriteRegStr HKLM "Software\LIUHAO GLOBAL\Jarvis" "Version" "${VERSION}"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "DisplayName" "Jarvis ${VERSION}"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "DisplayVersion" "${VERSION}"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "Publisher" "LIUHAO GLOBAL"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "UninstallString" '"$INSTDIR\Uninstall-Jarvis.exe"'
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "DisplayIcon" "$INSTDIR\assets\jarvis.ico"
SectionEnd

Section "Uninstall"
  Delete "$DESKTOP\Jarvis.lnk"
  Delete "$SMPROGRAMS\Jarvis.lnk"
  DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis"
  DeleteRegKey HKLM "Software\LIUHAO GLOBAL\Jarvis"
  RMDir /r "$INSTDIR"
  ; 数据目录（默认 D:\JarvisData）有意保留，不删除。
SectionEnd
