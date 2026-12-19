#!/usr/bin/env bash
# Installer for Warcraft Research Complete plugin in T3 Code and/or Antigravity.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PLUGIN_SRC="$(cd "$SCRIPT_DIR/.." && pwd)"
PLUGIN_NAME="warcraft-research-complete"
T3_PROVIDERS_DIR="${T3CODE_HOME:-$HOME/.t3}/userdata/providers/antigravity"
T3_CLIENT_SETTINGS="${T3CODE_HOME:-$HOME/.t3}/userdata/client-settings.json"
AGY_GLOBAL_PLUGINS="${HOME}/.gemini/config/plugins"

INSTALL_T3=1
INSTALL_AGY=0
WORKSPACE_DIR=""
MUTE_T3=0
UNINSTALL=0
FACTION=""

usage() {
  cat <<'EOF'
Usage: install-t3.sh [options]

Options:
  --t3                  Install into T3 Code's Antigravity profile(s) (default)
  --agy                 Also install globally for Antigravity CLI/App (~/.gemini/config/plugins)
  --workspace <dir>     Install only into <dir>/.agents/plugins/warcraft-research-complete
  --faction <name>      Set initial faction: human | orc | undead | nightelf | naga | random
  --mute-t3             Disable built-in T3 Code chime (sound -> off, notifications-and-sound -> notifications)
  --uninstall           Remove the plugin from T3 Code / Antigravity / workspace
  -h, --help            Show this help

Notes for T3 Code:
  - Installs as a native Antigravity plugin under <profile>/config/plugins/ (NOT config/hooks.json),
    so T3 Code's built-in Antigravity text generation (thread titles, commit messages) keeps working.
  - Internal T3 Code text-generation runs (t3-antigravity-text-*) and subagents are skipped automatically.
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --t3) INSTALL_T3=1; shift ;;
    --agy) INSTALL_AGY=1; shift ;;
    --workspace) WORKSPACE_DIR="${2:?Missing workspace path}"; INSTALL_T3=0; shift 2 ;;
    --faction) FACTION="${2:?Missing faction}"; shift 2 ;;
    --mute-t3) MUTE_T3=1; shift ;;
    --uninstall) UNINSTALL=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 1 ;;
  esac
done

copy_plugin_to() {
  local dest="$1"
  mkdir -p "$(dirname "$dest")"
  rm -rf "$dest"
  mkdir -p "$dest"
  cp "$PLUGIN_SRC/plugin.json" "$PLUGIN_SRC/hooks.json" "$PLUGIN_SRC/README.md" "$PLUGIN_SRC/LICENSE" "$dest/"
  cp -R "$PLUGIN_SRC/assets" "$PLUGIN_SRC/scripts" "$PLUGIN_SRC/skills" "$dest/"
  rm -rf "$dest/scripts/__pycache__"
  chmod +x "$dest/scripts/"*.sh "$dest/scripts/"*.py
  echo "  Installed -> $dest"
}

mute_t3_chime() {
  if [ ! -f "$T3_CLIENT_SETTINGS" ]; then
    echo "  [skip] T3 Code client-settings.json not found at $T3_CLIENT_SETTINGS"
    return 0
  fi
  cp "$T3_CLIENT_SETTINGS" "${T3_CLIENT_SETTINGS}.bak"
  python3 - "$T3_CLIENT_SETTINGS" <<'PY'
import json, sys
from pathlib import Path

p = Path(sys.argv[1])
data = json.loads(p.read_text(encoding="utf-8"))
old = data.get("notificationMode")
if old == "sound":
    data["notificationMode"] = "off"
elif old == "notifications-and-sound":
    data["notificationMode"] = "notifications"
else:
    print(f"  [ok] T3 Code notificationMode is already '{old}' (unchanged)")
    sys.exit(0)

p.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
print(f"  [ok] T3 Code notificationMode: '{old}' -> '{data['notificationMode']}' (backup: {p}.bak)")
PY
}

if [ "$UNINSTALL" -eq 1 ]; then
  echo "Uninstalling $PLUGIN_NAME..."
  if [ -n "$WORKSPACE_DIR" ]; then
    rm -rf "$WORKSPACE_DIR/.agents/plugins/$PLUGIN_NAME"
    echo "  Removed $WORKSPACE_DIR/.agents/plugins/$PLUGIN_NAME"
  else
    if [ -d "$T3_PROVIDERS_DIR" ]; then
      for profile in "$T3_PROVIDERS_DIR"/*; do
        [ -d "$profile" ] || continue
        if [ -d "$profile/config/plugins/$PLUGIN_NAME" ]; then
          rm -rf "$profile/config/plugins/$PLUGIN_NAME"
          echo "  Removed $profile/config/plugins/$PLUGIN_NAME"
        fi
      done
    fi
    if [ -d "$AGY_GLOBAL_PLUGINS/$PLUGIN_NAME" ]; then
      rm -rf "$AGY_GLOBAL_PLUGINS/$PLUGIN_NAME"
      echo "  Removed $AGY_GLOBAL_PLUGINS/$PLUGIN_NAME"
    fi
  fi
  echo "Uninstall complete. Restart T3 Code / start a new thread for changes to take effect."
  exit 0
fi

# 1. Download & verify Warcraft III sound files
"$SCRIPT_DIR/fetch-sounds.sh"

# 2. Optional faction choice
if [ -n "$FACTION" ]; then
  "$SCRIPT_DIR/configure.sh" faction "$FACTION" >/dev/null
  echo "  Set default faction: $FACTION"
fi

# 3. Install plugin files
if [ -n "$WORKSPACE_DIR" ]; then
  copy_plugin_to "$WORKSPACE_DIR/.agents/plugins/$PLUGIN_NAME"
else
  if [ "$INSTALL_T3" -eq 1 ]; then
    if [ -d "$T3_PROVIDERS_DIR" ]; then
      found=0
      for profile in "$T3_PROVIDERS_DIR"/*; do
        [ -d "$profile/config" ] || continue
        copy_plugin_to "$profile/config/plugins/$PLUGIN_NAME"
        found=1
      done
      if [ "$found" -eq 0 ]; then
        echo "  [warn] No Antigravity profiles found under $T3_PROVIDERS_DIR" >&2
      fi
    else
      echo "  [warn] T3 Code Antigravity provider directory not found: $T3_PROVIDERS_DIR" >&2
    fi
  fi

  if [ "$INSTALL_AGY" -eq 1 ]; then
    if command -v agy >/dev/null 2>&1; then
      agy plugin install "$PLUGIN_SRC"
    else
      copy_plugin_to "$AGY_GLOBAL_PLUGINS/$PLUGIN_NAME"
    fi
  fi
fi

# 4. Optionally mute T3 Code's built-in chime
if [ "$MUTE_T3" -eq 1 ]; then
  mute_t3_chime
fi

echo ""
echo "Ready! Start a new thread in T3 Code (or reload T3 Code) to activate the hook."
echo "Tip: Test the sound now with:"
echo "  $SCRIPT_DIR/configure.sh test"
