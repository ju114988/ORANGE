@echo off
title ORANGE - Dung server
echo Dang dung ORANGE tren cong 4000...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$p=(Get-NetTCPConnection -LocalPort 4000 -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty OwningProcess); if($p){Stop-Process -Id $p -Force; Write-Host 'Da dung server ORANGE.'} else {Write-Host 'Khong co server ORANGE dang chay tren cong 4000.'}"
pause

