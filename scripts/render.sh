#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."

case "${1:-}" in
  build)
    python scripts/restore_runtime_models.py
    python -m pip install --disable-pip-version-check -r requirements.txt
    npm --prefix frontend ci --include=dev --no-fund
    npm --prefix frontend run build
    ;;
  start)
    python scripts/restore_runtime_models.py
    export PYTHONPATH=src
    export SKYLENS_CORS_ORIGINS="${SKYLENS_CORS_ORIGINS:-}"
    export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
    exec python -m uvicorn backend.app.main:app --host "${SKYLENS_BIND_HOST:-0.0.0.0}" \
      --port "${PORT:-10000}" --workers 1
    ;;
  *)
    echo "Usage: bash scripts/render.sh build|start" >&2
    exit 2
    ;;
esac
