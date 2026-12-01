@echo off
setlocal
cd /d "%~dp0"
if not defined JBP_PYTHON set "JBP_PYTHON=%CD%\.venv\Scripts\python.exe"
"%JBP_PYTHON%" -B -m Scripts.human_validation_task14d %*
