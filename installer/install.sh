#!/usr/bin/env bash
# Integra research, read only
# https://codeberg.org/yi5/AnalG3N (based on OpenDJI)
set -euo pipefail
cd "$(dirname "$0")"

export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/Library/Android/sdk/platform-tools:$HOME/Android/Sdk/platform-tools:$PATH"
export DYLD_LIBRARY_PATH="/opt/homebrew/lib:/usr/local/lib:${DYLD_LIBRARY_PATH:-}"

PYTHON="python3"
if ! command -v "$PYTHON" >/dev/null 2>&1; then
    echo "[FAIL] python3 was not found. Please install Python 3."
    exit 1
fi

exec "$PYTHON" installer.py "$@"
