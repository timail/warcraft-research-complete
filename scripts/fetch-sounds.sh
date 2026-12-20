#!/usr/bin/env bash
# Thin wrapper around scripts/fetch.py (keeps backward compatibility).
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
exec python3 "$SCRIPT_DIR/fetch.py" "$@"
