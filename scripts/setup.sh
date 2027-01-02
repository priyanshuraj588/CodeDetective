#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
umask 077
python3 -m venv .venv
if .venv/bin/python -c 'import platform,sys; sys.exit(not (sys.platform=="linux" and platform.machine()=="x86_64" and sys.version_info[:2]==(3,13)))'; then
    .venv/bin/python -m pip install --only-binary=:all: --require-hashes -r scripts/manifests/core.lock
else
    echo "Wheel hashes cover Linux x86-64 Python 3.13 only. Using version pins." >&2
    .venv/bin/python -m pip install -r requirements-dev.txt
fi
.venv/bin/python -m pip check
.venv/bin/alembic upgrade head
