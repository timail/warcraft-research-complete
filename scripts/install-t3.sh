#!/usr/bin/env bash
# Backward-compatible wrapper delegating to scripts/install.sh.
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"
exec "$SCRIPT_DIR/install.sh" "$@"
