@echo off
setlocal
cd /d "%~dp0"
where git >nul 2>&1 || (echo Install Git for Windows first. & pause & exit /b 1)
git rev-parse --is-inside-work-tree >nul 2>&1 || (echo Run this from your cloned VICTOR repository. & pause & exit /b 1)
git symbolic-ref --quiet --short HEAD | findstr /x /c:"main" >nul || (echo Switch to main before updating. & pause & exit /b 1)
git diff --quiet || (echo Local tracked changes detected. Commit or stash them before updating. & pause & exit /b 1)
git diff --cached --quiet || (echo Staged changes detected. Commit or stash them before updating. & pause & exit /b 1)
echo Checking GitHub for updates...
git pull --ff-only origin main
if errorlevel 1 (
  echo Update failed. Your current checkout was not force-reset.
  echo You can launch the existing version with start-victor.bat.
  pause
  exit /b 1
)
echo Testing updated backend...
python -m unittest -v test_agent.py
if errorlevel 1 (echo Tests failed. VICTOR will not launch automatically. & pause & exit /b 1)
echo Updated successfully. Starting VICTOR...
call start-victor.bat
