@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Existing CPU Python environment is required. See docs\task10b\CAMPUS_EXECUTION_GUIDE.md.
  exit /b 2
)
".venv\Scripts\python.exe" -B -m Scripts.sheshnag_cli %*
exit /b %errorlevel%
