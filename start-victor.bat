@echo off
cd /d "%~dp0"
where python >nul 2>&1 || (echo Python 3.10 or newer is required. Install it from python.org and add to PATH. & pause & exit /b 1)
where ollama >nul 2>&1 || echo Ollama is not on PATH. Install or start Ollama manually if needed.
python agent.py
if errorlevel 1 pause
