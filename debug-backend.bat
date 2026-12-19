@echo off
cd /d "%~dp0"
echo Backend debug mode only. No external browser is launched.
python agent.py --no-browser
if errorlevel 1 pause
