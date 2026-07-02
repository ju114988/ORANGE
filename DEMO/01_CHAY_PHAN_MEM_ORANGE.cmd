@echo off
title ORANGE DEMO - Chay phan mem
cd /d "%~dp0.."

set "NODE_EXE=D:\js\node.exe"
if not exist "%NODE_EXE%" set "NODE_EXE=node"

echo Dang chay backend ORANGE va mo trang demo...
start "ORANGE Backend" /min cmd /c "cd /d ""%CD%\rental_ai_backend"" && ""%NODE_EXE%"" server.js"
timeout /t 2 >nul
start "" "http://localhost:4000/"
pause
