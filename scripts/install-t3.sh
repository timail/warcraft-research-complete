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
LANG_ARG="auto"
FACTION=""

usage() {
  cat <<'EOF'
Usage: install-t3.sh [options]

Options:
  --t3                  Install into T3 Code's Antigravity profile(s) (default)
  --agy                 Also install globally for Antigravity CLI/App (~/.gemini/config/plugins)
  --workspace <dir>     Install only into <dir>/.agents/plugins/warcraft-research-complete
  --babylon             Enable Babylon mode (downloads all 10 languages, random language every turn!)
  --lang <code>         Language: en | ru | zh-cn | de | fr | cs | ko | es | pt-br | pl | babylon | all | auto
                        (default: auto — detects OS locale, falls back to en)
  --faction <name>      Voice: human | orc | undead | nightelf | naga | peon | peasant | acolyte | random
  --mute-t3             Disable built-in T3 Code chime (sound -> off, notifications-and-sound -> notifications)
  --uninstall           Remove the plugin from T3 Code / Antigravity / workspace
  -h, --help            Show this help

Notes for T3 Code:
  - Installs as a native Antigravity plugin under <profile>/config/plugins/ (NOT config/hooks.json),
    so T3 Code's built-in Antigravity text generation (thread titles, commit messages) keeps working.
  - Internal T3 Code text-generation runs (t3-antigravity-text-*) and subagents are skipped automatically.
EOF
}

detect_locale() {
  local raw="${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}"
  if [ -z "$raw" ] && command -v defaults >/dev/null 2>&1; then
    raw="$(defaults read -g AppleLocale 2>/dev/null || true)"
  fi
  local norm
  norm="$(printf '%s' "$raw" | cut -d. -f1 | tr '[:upper:]_' '[:lower:]-')"
  case "$norm" in
    ru|ru-*) echo "ru" ;;
    zh|zh-cn|zh-hans*) echo "zh-cn" ;;
    de|de-*) echo "de" ;;
    fr|fr-*) echo "fr" ;;
    cs|cs-*|cz|cz-*) echo "cs" ;;
    ko|ko-*|kr) echo "ko" ;;
    es|es-*) echo "es" ;;
    pt-br|pt) echo "pt-br" ;;
    pl|pl-*) echo "pl" ;;
    *) echo "en" ;;
  esac
}

while [ $# -gt 0 ]; do
  case "$1" in
    --t3) INSTALL_T3=1; shift ;;
    --agy) INSTALL_AGY=1; shift ;;
    --workspace) WORKSPACE_DIR="${2:?Missing workspace path}"; INSTALL_T3=0; shift 2 ;;
    --babylon|--babel|--вавилон) LANG_ARG="babylon"; shift ;;
    --lang|--language) LANG_ARG="${2:?Missing language code}"; shift 2 ;;
    --faction|--voice) FACTION="${2:?Missing voice name}"; shift 2 ;;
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

# 1. Resolve language & fetch sound pack(s)
FETCH_TARGET="$LANG_ARG"
CONFIG_LANG="$LANG_ARG"
if [ "$LANG_ARG" = "auto" ]; then
  DETECTED="$(detect_locale)"
  FETCH_TARGET="$DETECTED"
  CONFIG_LANG="$DETECTED"
  echo "Detected locale language: $DETECTED (override with --lang <code>, --babylon, or --lang all)"
elif [ "$LANG_ARG" = "all" ]; then
  FETCH_TARGET="all"
  CONFIG_LANG="$(detect_locale)"
elif [ "$LANG_ARG" = "babylon" ] || [ "$LANG_ARG" = "babel" ] || [ "$LANG_ARG" = "random" ] || [ "$LANG_ARG" = "вавилон" ]; then
  FETCH_TARGET="all"
  CONFIG_LANG="babylon"
  if [ -z "$FACTION" ]; then
    FACTION="random"
  fi
fi

"$SCRIPT_DIR/fetch-sounds.sh" "$FETCH_TARGET"

# 2. Save language & optional faction to user config
"$SCRIPT_DIR/configure.sh" lang "$CONFIG_LANG" >/dev/null
echo "  Set active mode/language: $CONFIG_LANG"
if [ -n "$FACTION" ]; then
  "$SCRIPT_DIR/configure.sh" faction "$FACTION" >/dev/null
  echo "  Set active voice: $FACTION"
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
echo "Tip: Test or browse all 10 languages with:"
echo "  $SCRIPT_DIR/configure.sh test"
echo "  $SCRIPT_DIR/configure.sh list"
