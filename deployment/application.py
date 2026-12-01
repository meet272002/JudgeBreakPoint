"""Existing API plus its verified static frontend, served on one local origin."""
import os
from pathlib import Path
from fastapi.staticfiles import StaticFiles

if os.environ.get('JBP_ENABLE_LIVE')=='1':
    raise RuntimeError('Portable TASK10 preview requires LIVE disabled')
from backend.main import app
from Scripts.common import ROOT

def attach_dashboard(application):
    application.mount('/',StaticFiles(directory=str(ROOT/'frontend/dist'),html=True,check_dir=False),name='research-dashboard')
    return application


attach_dashboard(app)
