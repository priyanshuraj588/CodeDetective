#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
.venv/bin/ruff check backend/app backend/tests
.venv/bin/ruff format --check backend/app backend/tests
.venv/bin/bandit -q -ll -r backend/app
.venv/bin/pytest backend/tests --cov=backend/app --cov-fail-under=91.18
