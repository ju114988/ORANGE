@echo off
title ORANGE DEMO - Nap du lieu mau
cd /d "%~dp0..\rental_ai_backend"

set "NPM_CMD=D:\js\npm.cmd"
if not exist "%NPM_CMD%" set "NPM_CMD=npm"

echo Dang nap du lieu mau vao MySQL database orange_rental...
echo Luu y: du lieu cu se bi reset ve du lieu demo.
"%NPM_CMD%" run db:init
pause
