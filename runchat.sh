#!/usr/bin/env bash
set -e

PORT="${1:-7070}"

echo "==> Stopping anything on port $PORT ..."
lsof -ti tcp:"$PORT" 2>/dev/null | xargs kill -9 2>/dev/null || true

echo "==> Loading .env ..."
export $(grep -v '^\s*#' .env | grep -v '^\s*$' | xargs)

echo "==> Starting app.py on port $PORT ..."
exec "$(dirname "$0")/venv/bin/python" "$(dirname "$0")/app.py"