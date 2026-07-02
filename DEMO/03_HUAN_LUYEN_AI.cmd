@echo off
title ORANGE DEMO - Huan luyen AI

echo Dang goi API huan luyen AI goi y gia thue...
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $model = Invoke-RestMethod -Uri 'http://localhost:4000/api/ai/price-model/train' -Method Post -ContentType 'application/json' -Body '{}'; Write-Host ('Model: ' + $model.code); Write-Host ('Thuat toan: ' + $model.algorithm); Write-Host ('So mau: ' + $model.trainingRows); Write-Host ('Sai so MAE: ' + $model.mae); Write-Host ('R2: ' + $model.r2) } catch { Write-Host $_.Exception.Message; exit 1 }"
pause
