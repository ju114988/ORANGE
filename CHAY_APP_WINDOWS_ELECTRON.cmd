@echo off
title ORANGE - Chay app Windows Electron
cd /d "%~dp0"

set "NPM_CMD=D:\js\npm.cmd"
if not exist "%NPM_CMD%" set "NPM_CMD=npm"

if not exist "node_modules" (
  echo Dang cai Electron lan dau...
  "%NPM_CMD%" install
  if errorlevel 1 goto error
)

echo Dang chay ORANGE dang app Windows...
"%NPM_CMD%" run desktop
pause
exit /b 0

:error
echo Khong chay duoc app Electron. Kiem tra Node.js hoac ket noi mang.
pause
exit /b 1

