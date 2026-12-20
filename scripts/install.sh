#!/usr/bin/env bash
# Universal macOS & Linux installer for Warcraft Research Complete (Babylon Mode).
set -euo pipefail

resolve_script_dir() {
  local src="$1" dir
  while [ -L "$src" ]; do
    dir="$(cd -- "$(dirname -- "$src")" && pwd -P)"
    src="$(readlink "$src")"
    case "$src" in
      /*) ;;
      *) src="$dir/$src" ;;
    esac
  done
  cd -- "$(dirname -- "$src")" && pwd -P
}

SCRIPT_DIR="$(resolve_script_dir "$0")"
PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.bun/bin:$PATH"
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
  echo "Error: Python 3.9+ is required. Install python3 (e.g. 'brew install python' or your OS package manager) and re-run." >&2
  exit 1
fi

exec "$PY" "$SCRIPT_DIR/wrc_install.py" "$@"
