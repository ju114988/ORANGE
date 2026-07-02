@echo off
title ORANGE - Chay nen thuc te
setlocal

echo Dang dung server cu o cong 4000 neu co...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$p=(Get-NetTCPConnection -LocalPort 4000 -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty OwningProcess); if($p){Stop-Process -Id $p -Force}"

echo Dang chay ORANGE o che do nen...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process -FilePath 'node' -ArgumentList 'server.js' -WorkingDirectory '%~dp0rental_ai_backend' -WindowStyle Hidden"

timeout /t 2 >nul
echo Mo trinh duyet tai http://localhost:4000/
start http://localhost:4000/
echo.
echo ORANGE dang chay nen.
echo De dung server, chay file DUNG_ORANGE.cmd
pause

