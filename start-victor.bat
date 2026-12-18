@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (python victor.py) else (py -3 victor.py)
if errorlevel 1 pause
