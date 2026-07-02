@echo off
title ORANGE - Trien khai thuc te
setlocal
cd /d "%~dp0rental_ai_backend"

set "NPM_CMD=D:\js\npm.cmd"
if not exist "%NPM_CMD%" set "NPM_CMD=npm"

echo ============================================
echo  ORANGE - TRIEN KHAI THUC TE
echo ============================================
echo.
echo [1/4] Kiem tra goi backend...
if not exist "node_modules" (
  echo Chua co node_modules, dang cai goi phu thuoc...
  "%NPM_CMD%" install
  if errorlevel 1 goto error
) else (
  echo Da co node_modules.
)

echo.
echo [2/4] Cap nhat quyen Chatbot RAG vao MySQL...
node -e "const fs=require('fs'); const mysql=require('mysql2/promise'); const {getDbConfig}=require('./config'); (async()=>{const db=getDbConfig(); const sql=fs.readFileSync('./database/migrate-rag-chatbot.sql','utf8').replace(/^USE\s+\w+;\s*/i,''); const conn=await mysql.createConnection({...db,multipleStatements:true}); await conn.query(sql); await conn.end(); console.log('Da cap nhat quyen rag:chat.');})().catch(e=>{console.error(e.message); process.exit(1);});"
if errorlevel 1 goto error

echo.
echo [3/4] Kiem tra backend...
node --check server.js
if errorlevel 1 goto error
node --check database\mysql-store.js
if errorlevel 1 goto error

echo.
echo [4/4] Chay ORANGE production local...
echo Link tren may nay: http://localhost:4000/
echo Neu demo cung mang LAN, lay IP may nay va mo: http://IP_MAY_NAY:4000/
echo Nhan Ctrl + C de dung server.
echo.
node server.js
pause
exit /b 0

:error
echo.
echo Trien khai that bai. Kiem tra lai MySQL, file .env hoac Node.js.
pause
exit /b 1

