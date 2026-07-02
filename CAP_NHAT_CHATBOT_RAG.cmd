@echo off
setlocal
cd /d "%~dp0rental_ai_backend"
echo Dang cap nhat quyen Chatbot RAG vao MySQL...
node -e "const fs=require('fs'); const mysql=require('mysql2/promise'); const {getDbConfig}=require('./config'); (async()=>{const db=getDbConfig(); const sql=fs.readFileSync('./database/migrate-rag-chatbot.sql','utf8').replace(/^USE\s+\w+;\s*/i,''); const conn=await mysql.createConnection({...db,multipleStatements:true}); await conn.query(sql); await conn.end(); console.log('Da cap nhat xong quyen rag:chat.');})().catch(e=>{console.error(e.message); process.exit(1);});"
pause

