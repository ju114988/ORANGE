@echo off
title ORANGE - Chay du an
cd /d "%~dp0rental_ai_backend"

set "NPM_CMD=D:\js\npm.cmd"
if not exist "%NPM_CMD%" set "NPM_CMD=npm"

echo Dang chay du an ORANGE tai http://localhost:4000/
echo Nhan Ctrl + C de dung server.
"%NPM_CMD%" start
pause
