@echo off
title ORANGE - Nap du lieu mau
cd /d "%~dp0rental_ai_backend"

set "NPM_CMD=D:\js\npm.cmd"
if not exist "%NPM_CMD%" set "NPM_CMD=npm"

echo Dang nap lai co so du lieu mau cho ORANGE...
echo Luu y: du lieu cu trong database orange_rental se bi reset.
"%NPM_CMD%" run db:init
pause
