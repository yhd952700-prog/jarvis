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

!include "MUI2.nsh"
!include "LogicLib.nsh"

Name "Jarvis 0.8.0"
OutFile "../dist/Jarvis-0.8.0-Setup.exe"
InstallDir "D:\Jarvis"
InstallDirRegKey HKLM "Software\LIUHAO GLOBAL\Jarvis" "InstallDir"
RequestExecutionLevel admin
SetCompressor zlib
ShowInstDetails show
ShowUninstDetails show

VIProductVersion "0.8.0.0"
VIAddVersionKey "ProductName" "Jarvis"
VIAddVersionKey "ProductVersion" "0.8.0"
VIAddVersionKey "CompanyName" "LIUHAO GLOBAL"
VIAddVersionKey "FileDescription" "Jarvis 0.8.0 安装器"
VIAddVersionKey "LegalCopyright" "LIUHAO GLOBAL"
VIAddVersionKey "FileVersion" "0.8.0.0"

!define MUI_ABORTWARNING
!define MUI_ICON "../dist/Jarvis-0.8.0/assets/jarvis.ico"
!define MUI_UNICON "../dist/Jarvis-0.8.0/assets/jarvis.ico"
!define MUI_WELCOMEPAGE_TITLE "安装 Jarvis 0.8.0"
!define MUI_WELCOMEPAGE_TEXT "将把 Jarvis（贾维斯）装到你的电脑上。$\r$\n$\r$\n安装完成后首次启动会弹出设置向导：数据目录 → 管理员账号 → 模型（模型 Key 由你自己填，安装器里没有 Key）。"
!define MUI_FINISHPAGE_TITLE "Jarvis 0.8.0 已安装"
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
  ${EndIf}
FunctionEnd

Section "Jarvis 程序文件" SecMain
  SetOutPath "$INSTDIR"
  File /r "../dist/Jarvis-0.8.0/*.*"
  ; 安装收尾（数据目录、快捷方式、首次启动）与 zip 安装共用 Install-Jarvis.ps1
  nsExec::ExecToLog 'powershell -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\Install-Jarvis.ps1" -SkipCopy'
  Pop $0
  ${If} $0 != 0
    MessageBox MB_ICONSTOP "安装收尾失败（Install-Jarvis.ps1 返回 $0）。程序文件已解压到 $INSTDIR，可以手动双击 Install-Jarvis.bat 重试。"
    Abort
  ${EndIf}
  WriteUninstaller "$INSTDIR\Uninstall-Jarvis.exe"
  WriteRegStr HKLM "Software\LIUHAO GLOBAL\Jarvis" "InstallDir" "$INSTDIR"
  WriteRegStr HKLM "Software\LIUHAO GLOBAL\Jarvis" "Version" "0.8.0"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "DisplayName" "Jarvis 0.8.0"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" "DisplayVersion" "0.8.0"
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
