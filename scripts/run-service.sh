#!/usr/bin/env sh
set -eu

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
PROJECT_ROOT="$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)"

VENV_PYTHON="$PROJECT_ROOT/.venv-linux/bin/python"
if [ ! -x "$VENV_PYTHON" ]; then
  echo "missing WSL virtualenv python: $VENV_PYTHON" >&2
  exit 1
fi

mkdir -p \
  "$PROJECT_ROOT/.runtime/paddlex" \
  "$PROJECT_ROOT/.runtime/xdg-cache" \
  "$PROJECT_ROOT/.runtime/home"

export OCR_SERVICE_PROVIDER="${OCR_SERVICE_PROVIDER:-paddle}"
export OCR_SERVICE_ALLOWED_ROOTS="${OCR_SERVICE_ALLOWED_ROOTS:-/mnt/d/Codex}"
export OCR_SERVICE_REQUEST_TIMEOUT_MS="${OCR_SERVICE_REQUEST_TIMEOUT_MS:-120000}"
export PADDLE_PDX_CACHE_HOME="${PADDLE_PDX_CACHE_HOME:-$PROJECT_ROOT/.runtime/paddlex}"
export XDG_CACHE_HOME="${XDG_CACHE_HOME:-$PROJECT_ROOT/.runtime/xdg-cache}"
export HOME="${HOME:-$PROJECT_ROOT/.runtime/home}"
export USERPROFILE="${USERPROFILE:-$HOME}"
export PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK="${PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK:-True}"

cd "$PROJECT_ROOT"
exec "$VENV_PYTHON" -m uvicorn ocr_service.app.main:app --host 127.0.0.1 --port 18080
