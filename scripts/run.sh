#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
umask 077
runtime=.venv
if [[ "${CD_RUNTIME:-}" == .venv-semantic ]]; then runtime=.venv-semantic; fi
if [[ ! -x "$runtime/bin/uvicorn" || ! -x "$runtime/bin/alembic" ]]; then
    echo "Missing $runtime. Run ./scripts/setup.sh or unset CD_RUNTIME for the core environment." >&2
    exit 1
fi
if ! "$runtime"/bin/alembic upgrade head; then
    echo "Database upgrade failed. Stop other servers and check CD_DATA permissions and backups." >&2
    exit 1
fi
exec "$runtime"/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port "${CD_PORT:-8000}" --no-access-log --no-proxy-headers --limit-concurrency 32
