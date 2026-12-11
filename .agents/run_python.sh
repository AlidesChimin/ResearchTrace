#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$ROOT_DIR${PYTHONPATH:+:$PYTHONPATH}"
if [ -x "$ROOT_DIR/.venv/bin/python3" ]; then
  exec "$ROOT_DIR/.venv/bin/python3" "$@"
fi
exec python3 "$@"
