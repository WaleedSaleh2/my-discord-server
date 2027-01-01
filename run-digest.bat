@echo off
rem Runs the weekly AI summary and keeps its output in data\digest.log
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
echo ==== %date% %time% >> data\digest.log
.venv\Scripts\python.exe ai_digest.py %* >> data\digest.log 2>&1
