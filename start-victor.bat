@echo off
setlocal
cd /d "%~dp0"
title VICTOR Arc Reactor v0.2.1
echo VICTOR Arc Reactor v0.2.1
echo Source directory: %CD%
where python >nul 2>&1 || (echo Python 3.10 or newer is required. & pause & exit /b 1)
where ollama >nul 2>&1 || echo Ollama is not on PATH. Install or start Ollama manually if needed.
python "%~dp0agent.py"
if errorlevel 1 pause
