@echo off
rem Jarvis 内部测试证书工具（安装信任）：显示证书信息，用户确认后才导入当前用户存储。
rem 普通安装 JARVIS 不会自动导入证书；本工具由用户主动运行。
chcp 65001 >nul
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0trust-jarvis-signing.ps1" -Action Install %*
set "RC=%ERRORLEVEL%"
echo.
pause
exit /b %RC%
