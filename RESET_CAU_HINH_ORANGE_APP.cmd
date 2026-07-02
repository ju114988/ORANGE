@echo off
title ORANGE - Reset cau hinh app Windows
echo Dang xoa cau hinh MySQL da luu cua app ORANGE...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$cfg=Join-Path $env:APPDATA 'ORANGE\\orange-db.env'; if(Test-Path $cfg){Remove-Item $cfg -Force; Write-Host 'Da xoa' $cfg} else {Write-Host 'Khong thay file cau hinh cu.'}"
echo.
echo Hay mo lai ORANGE, app se hoi cau hinh MySQL moi.
pause
