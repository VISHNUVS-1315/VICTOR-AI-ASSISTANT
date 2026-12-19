@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>&1 || (echo Install Python 3.10 or newer first. & pause & exit /b 1)
if not exist "%~dp0.venv-native\Scripts\python.exe" (
  python -m venv "%~dp0.venv-native"
  if errorlevel 1 (echo Virtual environment creation failed. & pause & exit /b 1)
)
"%~dp0.venv-native\Scripts\python.exe" -m pip install -r "%~dp0requirements-native.txt" -r "%~dp0requirements-desktop.txt"
if errorlevel 1 (echo Desktop setup failed. See the pip error above. & pause & exit /b 1)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0create-shortcut.ps1"
if errorlevel 1 echo Shortcut creation failed. You can still run start-victor.bat.
echo VICTOR native desktop setup complete.
exit /b 0
