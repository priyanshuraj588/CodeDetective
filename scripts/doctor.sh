#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
.venv/bin/python -V
git --version
.venv/bin/python -c 'import sqlite3; sqlite3.connect(":memory:").execute("CREATE VIRTUAL TABLE t USING fts5(body)"); print("FTS5 OK")'
.venv/bin/pip check
.venv/bin/alembic current
curl --max-time 2 -fsS http://127.0.0.1:11434/api/tags || echo "Ollama unavailable, deterministic mode ready"
.venv/bin/python -c 'from backend.app.sandbox.executor import status; s=status(); print("Rootless Docker",s.get("version","unavailable"),"·",s["reason"])'
