#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
umask 077
runtime=.venv
if [[ "${CD_RUNTIME:-}" == .venv-semantic ]]; then runtime=.venv-semantic; fi
"$runtime"/bin/alembic upgrade head
exec "$runtime"/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port "${CD_PORT:-8000}" --no-access-log --no-proxy-headers --limit-concurrency 32
