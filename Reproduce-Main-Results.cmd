@echo off
setlocal
cd /d "%~dp0"
if not defined JBP_PYTHON set "JBP_PYTHON=%CD%\.venv\Scripts\python.exe"
set "GROQ_API_KEY="
set "SHESHNAG_API_KEY="
set "HF_HUB_OFFLINE=1"
set "TRANSFORMERS_OFFLINE=1"
"%JBP_PYTHON%" -B -m Scripts.reproduce_main_results %*
