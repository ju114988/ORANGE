@echo off
title ORANGE - Phan mem quan ly phong tro
cd /d "%~dp0"

set "NODE_EXE=D:\js\node.exe"
if not exist "%NODE_EXE%" set "NODE_EXE=node"

echo Dang mo phan mem ORANGE...
echo Dia chi web: http://localhost:4000/

start "ORANGE Backend" /min cmd /c "cd /d ""%~dp0rental_ai_backend"" && ""%NODE_EXE%"" server.js"
timeout /t 2 >nul
start "" "http://localhost:4000/"

echo Neu trinh duyet chua mo, hay vao: http://localhost:4000/
pause
