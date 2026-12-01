#!/bin/sh
# Foreground application: one process, one worker, no detached inference.
set -eu
TASK_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$TASK_ROOT"
export JBP_ENABLE_LIVE=0
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export HF_HUB_CACHE="${HF_HUB_CACHE:-$TASK_ROOT/.cache/huggingface/hub}"
export JBP_STATE_DIR="${JBP_STATE_DIR:-$TASK_ROOT/.local-tmp/backend}"
exec "${JBP_PYTHON:-python3}" -B -m uvicorn deployment.application:app --host 127.0.0.1 --port "${JBP_PORT:-8000}" --workers 1 --no-access-log --timeout-graceful-shutdown 330
