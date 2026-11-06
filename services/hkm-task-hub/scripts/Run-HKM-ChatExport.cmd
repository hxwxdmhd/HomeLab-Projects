@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" exit /b 2
".venv\Scripts\python.exe" "scripts\chatgpt_export_sync.py" --run
exit /b %errorlevel%
