@echo off
setlocal
cd /d "%~dp0.."

where python >nul 2>nul
if errorlevel 1 (
  echo Python not found. Install Python 3.10+ and retry.
  pause
  exit /b 1
)

python scripts\review_server.py --open
if errorlevel 1 pause
