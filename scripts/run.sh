#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
umask 077
.venv/bin/alembic upgrade head
exec .venv/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port "${CD_PORT:-8000}" --no-access-log --no-proxy-headers --limit-concurrency 32
