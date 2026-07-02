@echo off
title ORANGE - Dong goi app Windows
cd /d "%~dp0"

set "NPM_CMD=D:\js\npm.cmd"
if not exist "%NPM_CMD%" set "NPM_CMD=npm"

if not exist "node_modules" (
  echo Dang cai Electron va cong cu dong goi...
  "%NPM_CMD%" install
  if errorlevel 1 goto error
)

echo Dang tao bo cai Windows cho ORANGE...
"%NPM_CMD%" run dist
if errorlevel 1 goto error

echo.
echo Da dong goi xong. Kiem tra thu muc:
echo %~dp0dist
pause
exit /b 0

:error
echo Dong goi that bai. Kiem tra log ben tren.
pause
exit /b 1

