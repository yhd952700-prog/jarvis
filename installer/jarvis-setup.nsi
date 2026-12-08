; Jarvis 0.8.0 — NSIS 安装器（Linux 下 makensis 交叉编译）
;
; 用法（打包机 Linux）：
;   makensis installer/jarvis-setup.nsi
; （编译期路径按脚本所在目录解析，即 installer/ → ../dist/...）
; 产物：../dist/Jarvis-0.8.0-Setup.exe（内含 dist/Jarvis-0.8.0 全树，zlib 压缩）
;
; 安装流程：解压到安装目录 → 运行 Install-Jarvis.ps1 -SkipCopy（数据目录、
; 快捷方式、首次启动均由该脚本负责，与 zip 安装共用同一套逻辑）。
; 卸载：控制面板 → 卸载 Jarvis；只删程序目录，数据目录默认保留。
; 模型 Key：安装器不含任何 Key，用户在首次向导里自己填。
;
; 加固（v1.0，2026-12-06）：注册表旧 InstallDir 不再由 InstallDirRegKey 盲目沿用，
; .onInit 手动校验（三件齐全才沿用）；.onVerifyInstDir 拦截 D:\JarvisData；
; 解压后按 diagnostics.py _INSTALL_REQUIRED_ENTRIES 逐项核对，缺失即中止。
; 版本参数化（Phase 3 repro 线）：版本与 payload 目录由 -D 传入，
;   makensis -DJARVIS_VERSION=0.6.0 -DJARVIS_PAYLOAD_DIR=../dist/Jarvis-0.6.0 installer/jarvis-setup.nsi
; 不传时默认 0.8.0（与改动前行为一致）。不要再手改文件里的版本字串。
; 注意：payload 目录必须是已组装好的安装树（含 runtime/python.exe 等，
; 见 REQUIRED-FILES-CHECK）；Linux 上组装安装树须在 Windows 构建机完成，
; 这里只做交叉编译。

!ifndef JARVIS_VERSION
  !define JARVIS_VERSION "0.8.0"
!endif
!ifndef JARVIS_PAYLOAD_DIR
  !define JARVIS_PAYLOAD_DIR "../dist/Jarvis-0.8.0"
!endif

!include "MUI2.nsh"
!include "LogicLib.nsh"

Name "Jarvis ${JARVIS_VERSION}"
OutFile "../dist/Jarvis-${JARVIS_VERSION}-Setup.exe"
InstallDir "D:\Jarvis"
RequestExecutionLevel admin
SetCompressor zlib
ShowInstDetails show
ShowUninstDetails show

VIProductVersion "${JARVIS_VERSION}.0"
VIAddVersionKey "ProductName" "Jarvis"
VIAddVersionKey "ProductVersion" "${JARVIS_VERSION}"
VIAddVersionKey "CompanyName" "LIUHAO GLOBAL"
VIAddVersionKey "FileDescription" "Jarvis ${JARVIS_VERSION} 安装器"
VIAddVersionKey "LegalCopyright" "LIUHAO GLOBAL"
VIAddVersionKey "FileVersion" "${JARVIS_VERSION}.0"

!define MUI_ABORTWARNING
!define MUI_ICON "${JARVIS_PAYLOAD_DIR}/assets/jarvis.ico"
!define MUI_UNICON "${JARVIS_PAYLOAD_DIR}/assets/jarvis.ico"
!define MUI_WELCOMEPAGE_TITLE "安装 Jarvis ${JARVIS_VERSION}"
!define MUI_WELCOMEPAGE_TEXT "将把 Jarvis（贾维斯）装到你的电脑上。$\r$\n$\r$\n安装完成后首次启动会弹出设置向导：数据目录 → 管理员账号 → 模型（模型 Key 由你自己填，安装器里没有 Key）。"
!define MUI_FINISHPAGE_TITLE "Jarvis ${JARVIS_VERSION} 已安装"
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
  File /r "${JARVIS_PAYLOAD_DIR}/*.*"
  ; REQUIRED-FILES-CHECK-BEGIN（与 src/desktop/diagnostics.py 的 _INSTALL_REQUIRED_ENTRIES 逐项一致；改动须同步三处，见 tests/test_installer_required_files.py）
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
  ; 安装收尾（数据目录、快捷方式、首次启动）与 zip 安装共用 Install-Jarvis.ps1
  nsExec::ExecToLog 'powershell -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\Install-Jarvis.ps1" -SkipCopy'
  Pop $0
  ${If} $0 != 0
    MessageBox MB_ICONSTOP "安装收尾失败（Install-Jarvis.ps1 返回 $0）。程序文件已解压到 $INSTDIR，可以手动双击 Install-Jarvis.bat 重试。"
    Abort
  ${EndIf}
  WriteUninstaller "$INSTDIR\Uninstall-Jarvis.exe"
  WriteRegStr HKLM "Software\LIUHAO GLOBAL\Jarvis" "InstallDir" "$INSTDIR"
  WriteRegStr HKLM "Software\LIUHAO GLOBAL\Jarvis" "Version" "${JARVIS_VERSION}"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "DisplayName" "Jarvis ${JARVIS_VERSION}"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "DisplayVersion" "${JARVIS_VERSION}"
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
