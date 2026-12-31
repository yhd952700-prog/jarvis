@echo off
rem Jarvis 内部测试证书工具（移除信任）：只移除本工具自己装入的证书，
rem 此前已存在的同一证书不会被删除。
chcp 65001 >nul
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0trust-jarvis-signing.ps1" -Action Remove %*
set "RC=%ERRORLEVEL%"
echo.
pause
exit /b %RC%
