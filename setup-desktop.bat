@echo off
setlocal
cd /d "%~dp0"
echo Installing optional desktop and screen capture libraries into the current Python environment...
python -m pip install -r "%~dp0requirements-desktop.txt"
if errorlevel 1 (echo Installation failed. & pause & exit /b 1)
echo Desktop libraries installed. Launch VICTOR normally.
pause
