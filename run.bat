@echo off
title FamilyShield AI
setlocal

cd /d %~dp0
if exist backend\.venv\Scripts\uvicorn.exe (
    cd backend
) else if exist ..\backend\.venv\Scripts\uvicorn.exe (
    cd ..\backend
)

echo ========================================================
echo               FamilyShield AI Prototype
echo ========================================================
echo Starting backend server on http://localhost:8000 ...
echo Opening your web browser...

start http://localhost:8000

.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
pause
