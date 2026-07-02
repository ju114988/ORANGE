@echo off
title ORANGE DEMO - Kiem tra nhanh

echo Kiem tra backend, database, dang nhap va AI...
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $health = Invoke-RestMethod -Uri 'http://localhost:4000/api/health'; Write-Host ('Backend: ' + $health.app + ' / DB: ' + $health.database); $rooms = Invoke-RestMethod -Uri 'http://localhost:4000/api/rooms'; Write-Host ('So phong demo: ' + $rooms.Count); $loginBody = @{ username = 'chutro01'; password = '12345678' } | ConvertTo-Json; $login = Invoke-RestMethod -Uri 'http://localhost:4000/api/auth/login' -Method Post -ContentType 'application/json' -Body $loginBody; Write-Host ('Dang nhap demo: ' + $login.user.fullName); $ai = Invoke-RestMethod -Uri 'http://localhost:4000/api/ai/price-model'; Write-Host ('AI trained: ' + $ai.trained + ' / Mau huan luyen: ' + $ai.trainingSamples) } catch { Write-Host $_.Exception.Message; exit 1 }"
pause
