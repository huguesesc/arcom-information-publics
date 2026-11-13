@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Install Python 3.12 from python.org, including the Python launcher, then retry.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" py -3.12 -m venv .venv
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" scripts\fetch_dashboard_data.py
if errorlevel 1 goto failed
echo Setup complete. Double-click launch_dashboard.cmd.
pause
exit /b 0
:failed
echo Setup failed. Keep this window open and share the error with the team.
pause
exit /b 1
