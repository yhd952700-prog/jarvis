@echo off
rem Jarvis one-click launcher - double-click to start.
rem Default: native desktop shell (pywebview + WebView2) via pythonw, no console window.
rem --web: browser mode instead (gateway + system browser).
rem Only uses the bundled runtime\python*.exe. No system Python, no venv,
rem no package installs, no Node, no build at startup. Chinese text appears
rem only in echo messages, same as the original launcher.
setlocal
set PYTHONDONTWRITEBYTECODE=1
cd /d "%~dp0"

rem Detect --web (browser mode) anywhere in the arguments; the rest is
rem forwarded to the launcher that actually runs.
set "WEB=0"
set "FWD="
for %%A in (%*) do if /i "%%~A"=="--web" (set "WEB=1") else call set "FWD=%%FWD%% %%A"
if "%WEB%"=="1" goto :web

rem 1) Desktop shell needs the bundled pythonw, its entry script and the
rem    prebuilt console page. If the package is incomplete, say so in plain
rem    language and stop (pythonw has no console, so this check must happen
rem    here, before we detach).
if not exist "runtime\pythonw.exe" (
  echo.
  echo [FAIL] 安装文件不完整：缺少 runtime\pythonw.exe，程序无法启动。
  echo        请重新下载完整的一键安装包，解压后再试。
  echo.
  pause
  exit /b 1
)
if not exist "scripts\liuhao_desktop.py" (
  echo.
  echo [FAIL] 安装文件不完整：缺少 scripts\liuhao_desktop.py，程序无法启动。
  echo        请重新下载完整的一键安装包，解压后再试。
  echo.
  pause
  exit /b 1
)
if not exist "console\index.html" (
  echo.
  echo [FAIL] 安装文件不完整：缺少控制台页面 console\index.html。
  echo        请重新下载完整的一键安装包，解压后再试。
  echo.
  pause
  exit /b 1
)

rem 2) Default: native desktop window + tray. First run opens the graphical
rem    setup wizard (admin account + model, skippable) before the shell starts.
rem    start detaches: this black window closes at once, Jarvis keeps running
rem    in the tray. Close the window only hides it to the tray; quit from the
rem    tray menu to stop the service.
echo.
echo 正在启动贾维斯，请稍等...
echo （桌面窗口打开后，这个黑窗口会自动关闭；关窗口不会停服务，托盘里退出才停。）
echo.
start "" "runtime\pythonw.exe" "scripts\liuhao_desktop.py" app %FWD%
exit /b 0

:web
rem Browser mode (fallback): gateway + system browser, with a console window.
rem The installed launcher runs the first-run wizard when needed, then starts
rem the gateway the same way the desktop shell does.
if not exist "runtime\python.exe" (
  echo.
  echo [FAIL] 安装文件不完整：缺少 runtime\python.exe，程序无法启动。
  echo        请重新下载完整的一键安装包，解压后再试。
  echo.
  pause
  exit /b 1
)
if not exist "console\index.html" (
  echo.
  echo [FAIL] 安装文件不完整：缺少控制台页面 console\index.html。
  echo        请重新下载完整的一键安装包，解压后再试。
  echo.
  pause
  exit /b 1
)
echo.
echo 正在以浏览器模式启动贾维斯，请稍等...
echo （这个黑窗口不要关，关了贾维斯就停了；可以最小化。）
echo.
"runtime\python.exe" "scripts\launch_installed.py" %FWD%
if errorlevel 1 (
  echo.
  echo [FAIL] 贾维斯启动失败（见上方提示）。
  echo        请把这个黑窗口最后一段文字发回来，我们帮你看。
  echo.
  pause
  exit /b 1
)
