@echo off
set PORT=%1
if "%PORT%"=="" set PORT=8000
cd /d "%~dp0backend"
echo Starting Study Hub at http://127.0.0.1:%PORT%
"%~dp0.venv\Scripts\python.exe" -m uvicorn main:app --host 127.0.0.1 --port %PORT% --reload
