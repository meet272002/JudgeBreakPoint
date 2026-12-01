@echo off
setlocal
cd /d "%~dp0"
if not defined JBP_PYTHON set "JBP_PYTHON=%CD%\.venv\Scripts\python.exe"
if not exist "%JBP_PYTHON%" (
  echo Select an existing Python environment with JBP_PYTHON. See docs\task14c\FINAL_DEMO_GUIDE.md.
  exit /b 1
)
set "JBP_ENABLE_LIVE=0"
set "GROQ_API_KEY="
set "SHESHNAG_API_KEY="
set "JBP_OPERATOR_TOKEN="
set "JBP_OPERATOR_TOKEN_FILE="
set "JBP_LIVE_PROFILES_FILE="
set "HF_HUB_OFFLINE=1"
set "TRANSFORMERS_OFFLINE=1"
if not defined JBP_STATE_DIR set "JBP_STATE_DIR=%CD%\.local-tmp\final-demo"
if not defined JBP_PORT set "JBP_PORT=8784"
"%JBP_PYTHON%" -B -c "import os; from Scripts.common import ROOT; from Scripts.import_sheshnag_release import install; install(os.environ['JBP_STATE_DIR'],ROOT/'experiment_runs/sheshnag_final_release')"
if errorlevel 1 exit /b 1
echo Final read-only research demo: http://127.0.0.1:%JBP_PORT%
echo Hosted execution disabled. Press Ctrl+C to stop.
"%JBP_PYTHON%" -B -m uvicorn deployment.application:app --host 127.0.0.1 --port "%JBP_PORT%" --workers 1 --no-access-log
