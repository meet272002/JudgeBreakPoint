@echo off
setlocal
cd /d "%~dp0"
set "JBP_ENABLE_LIVE=0"
if not exist ".venv\Scripts\python.exe" (
  echo Existing CPU environment is missing. See README.md.
  exit /b 1
)
if not exist "frontend\node_modules\vite" (
  echo Run npm ci inside frontend once, then retry.
  exit /b 1
)
powershell -NoProfile -Command "try { $h=Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/health' -TimeoutSec 3; if ($h.live_execution_enabled) { exit 2 }; if ($h.ready -and $h.automatic_model_initialization -eq $false) { exit 0 }; exit 2 } catch { exit 1 }"
if errorlevel 2 (
  echo Port 8000 is occupied by an unexpected or LIVE-enabled service. Stop it first.
  exit /b 1
)
if errorlevel 1 start "JudgeBreakPoint backend" /B ".venv\Scripts\python.exe" -B -m backend --port 8000
echo Backend: http://127.0.0.1:8000
echo Frontend: http://localhost:5173
powershell -NoProfile -Command "try { $r=Invoke-WebRequest 'http://localhost:5173' -UseBasicParsing -TimeoutSec 3; if ($r.Content -match 'JudgeBreakPoint') { exit 0 }; exit 2 } catch { exit 1 }"
if errorlevel 2 (
  echo Port 5173 is occupied by another service. Stop it first.
  exit /b 1
)
if not errorlevel 1 exit /b 0
cd frontend
call npm run dev
