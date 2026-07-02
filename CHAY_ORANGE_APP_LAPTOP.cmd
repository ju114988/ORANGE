@echo off
title ORANGE - App laptop
setlocal

set "ROOT=%~dp0"
set "BACKEND=%ROOT%rental_ai_backend"
set "NODE=D:\js\node.exe"
if not exist "%NODE%" set "NODE=node"

echo Dang dung server ORANGE cu o cong 4000 neu co...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$p=(Get-NetTCPConnection -LocalPort 4000 -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty OwningProcess); if($p){Stop-Process -Id $p -Force}"

echo Dang chay backend ORANGE...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process -FilePath '%NODE%' -ArgumentList 'server.js' -WorkingDirectory '%BACKEND%' -WindowStyle Hidden"

timeout /t 2 >nul

set "EDGE=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if not exist "%EDGE%" set "EDGE=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
set "CHROME=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" set "CHROME=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"

if exist "%EDGE%" (
  start "" "%EDGE%" --app=http://localhost:4000/ --user-data-dir="%LOCALAPPDATA%\ORANGE_App"
  goto done
)

if exist "%CHROME%" (
  start "" "%CHROME%" --app=http://localhost:4000/ --user-data-dir="%LOCALAPPDATA%\ORANGE_App"
  goto done
)

start http://localhost:4000/

:done
echo.
echo ORANGE dang chay nhu app tren laptop.
echo De dung server, chay DUNG_ORANGE.cmd
pause

