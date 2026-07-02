@echo off
title ORANGE - Tao shortcut laptop
setlocal

set "TARGET=%~dp0CHAY_ORANGE_APP_LAPTOP.cmd"
set "SHORTCUT=%USERPROFILE%\Desktop\ORANGE.lnk"

powershell -NoProfile -ExecutionPolicy Bypass -Command "$ws=New-Object -ComObject WScript.Shell; $s=$ws.CreateShortcut('%SHORTCUT%'); $s.TargetPath='%TARGET%'; $s.WorkingDirectory='%~dp0'; $s.Description='ORANGE - Quan ly phong tro'; $s.IconLocation='%SystemRoot%\System32\shell32.dll,220'; $s.Save()"

echo Da tao shortcut ORANGE ngoai Desktop.
echo Bam icon ORANGE de chay phan mem nhu app laptop.
pause

