#!/usr/bin/env bash
# Thin wrapper delegating to scripts/fetch.py (Python 3.9+ stdlib, parallel, SHA-256 verified).
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"
PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
export PATH

find_python3() {
  local cand
  for cand in "$(command -v python3 2>/dev/null || true)" /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
    [ -n "$cand" ] && [ -x "$cand" ] || continue
    if [ "$(uname -s)" = "Darwin" ] && [ "$cand" = "/usr/bin/python3" ]; then
      xcode-select -p >/dev/null 2>&1 || continue
    fi
    if "$cand" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1; then
      printf '%s\n' "$cand"
      return 0
    fi
  done
  return 1
}

PY="$(find_python3 || true)"
if [ -z "$PY" ]; then
  echo "Error: Python 3.9+ is required." >&2
  exit 1
fi

exec "$PY" "$SCRIPT_DIR/fetch.py" "$@"
