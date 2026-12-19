@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>&1 || (echo Python 3.10 or newer is required. & pause & exit /b 1)
set "PY=%~dp0.venv-native\Scripts\python.exe"
if not exist "%PY%" (
  echo First-time native desktop setup required.
  call "%~dp0setup-native.bat"
  if errorlevel 1 exit /b 1
)
"%PY%" -c "from PySide6.QtWebEngineWidgets import QWebEngineView" >nul 2>&1
if errorlevel 1 (
  echo Repairing desktop dependencies...
  call "%~dp0setup-native.bat"
  if errorlevel 1 exit /b 1
)
start "" "%~dp0.venv-native\Scripts\pythonw.exe" "%~dp0desktop_app.py"
