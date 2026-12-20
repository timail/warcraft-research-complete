#!/usr/bin/env bash
# Installer for Warcraft Research Complete (Babylon Mode by default) in T3 Code & Antigravity.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PLUGIN_SRC="$(cd "$SCRIPT_DIR/.." && pwd)"
PLUGIN_NAME="warcraft-research-complete"
T3_USERDATA="${T3CODE_HOME:-$HOME/.t3}/userdata"
T3_PROVIDERS_DIR="$T3_USERDATA/providers/antigravity"
T3_CLIENT_SETTINGS="$T3_USERDATA/client-settings.json"
T3_SERVER_SETTINGS="$T3_USERDATA/settings.json"
AGY_GLOBAL_PLUGINS="${HOME}/.gemini/config/plugins"
LOCAL_BIN="${HOME}/.local/bin"

INSTALL_T3=1
INSTALL_AGY=0
EXPLICIT_T3=0
WORKSPACE_DIR=""
MUTE_T3=0
RESTORE_T3=0
UNINSTALL=0
QUIET=0
LANG_ARG="babylon"
LANGS_ARG=""
FACTION=""

usage() {
  cat <<'EOF'
Usage: install-t3.sh [options]

Default behavior:
  Installs into T3 Code's Antigravity profile(s) with BABYLON MODE enabled
  (uniform random Warcraft III completion language on every turn — never repeats twice in a row!).

Options:
  --t3                  Install into T3 Code's Antigravity profile(s) (default)
  --agy                 Also install globally for Antigravity CLI/App (~/.gemini/config/plugins)
  --workspace <dir>     Install only into <dir>/.agents/plugins/warcraft-research-complete
  --babylon             Explicitly enable Babylon Mode (default)
  --langs <codes>       Lowkey option: subset of languages (e.g. en,ru,zh-cn) or 1 language (e.g. ru)
  --lang <code>         Lowkey option: lock to a single language (en|ru|zh-cn|de|fr|cs|pt-br|ko|es|pl)
  --faction <name>      Voice: human | orc | undead | nightelf | naga | peon | peasant | acolyte | random
  --mute-t3             Mute T3 Code's built-in chime (saves one-time backup at client-settings.json.bak)
  --restore-t3          Restore T3 Code's notificationMode from client-settings.json.bak
  --uninstall           Remove installed plugin (respects --t3 / --agy / --workspace)
  --quiet               Skip the celebratory test sound at the end of install
  -h, --help            Show this help
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --t3) INSTALL_T3=1; EXPLICIT_T3=1; shift ;;
    --agy) INSTALL_AGY=1; shift ;;
    --no-t3) INSTALL_T3=0; shift ;;
    --workspace) WORKSPACE_DIR="${2:?Missing workspace path}"; INSTALL_T3=0; shift 2 ;;
    --babylon|--babel|--вавилон) LANG_ARG="babylon"; LANGS_ARG=""; shift ;;
    --langs) LANGS_ARG="${2:?Missing language list}"; shift 2 ;;
    --lang|--language) LANG_ARG="${2:?Missing language code}"; LANGS_ARG=""; shift 2 ;;
    --faction|--voice) FACTION="${2:?Missing voice name}"; shift 2 ;;
    --mute-t3) MUTE_T3=1; shift ;;
    --restore-t3) RESTORE_T3=1; shift ;;
    --uninstall) UNINSTALL=1; shift ;;
    --quiet) QUIET=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 1 ;;
  esac
done

canonical_dir() {
  (cd "$1" 2>/dev/null && pwd -P) || true
}

copy_plugin_to() {
  local dest="$1"
  local src_real dest_real parent stage
  src_real="$(canonical_dir "$PLUGIN_SRC")"
  dest_real="$(canonical_dir "$dest")"

  if [ -n "$dest_real" ] && [ "$src_real" = "$dest_real" ]; then
    echo "  [skip] Source and destination are the same directory ($dest)"
    return 0
  fi

  parent="$(dirname "$dest")"
  mkdir -p "$parent"
  stage="$(mktemp -d "${parent}/.${PLUGIN_NAME}.stage.XXXXXX")"
  trap 'rm -rf "$stage"' RETURN

  cp "$PLUGIN_SRC/plugin.json" "$PLUGIN_SRC/hooks.json" "$PLUGIN_SRC/README.md" "$PLUGIN_SRC/LICENSE" "$stage/"
  cp -R "$PLUGIN_SRC/assets" "$PLUGIN_SRC/scripts" "$PLUGIN_SRC/skills" "$stage/"
  rm -rf "$stage/scripts/__pycache__"
  chmod +x "$stage/scripts/"*.sh "$stage/scripts/"*.py

  rm -rf "${dest:?}"
  mv "$stage" "$dest"
  trap - RETURN
  echo "  Installed -> $dest"
}

install_cli_shim() {
  local target_configure="$1"
  [ -x "$target_configure" ] || return 0
  mkdir -p "$LOCAL_BIN"
  cat > "$LOCAL_BIN/warcraft-sound" <<EOF
#!/usr/bin/env bash
exec "$target_configure" "\$@"
EOF
  chmod +x "$LOCAL_BIN/warcraft-sound"
  echo "  CLI shim  -> $LOCAL_BIN/warcraft-sound"
}

warn_if_t3_running() {
  if command -v pgrep >/dev/null 2>&1 && pgrep -if "T3 Code" >/dev/null 2>&1; then
    echo "  [note] T3 Code Desktop is currently running. Electron caches client-settings.json in memory;"
    echo "         quit & reopen T3 Code (or toggle Settings -> General -> Thread notifications) so the change sticks."
  fi
}

warn_other_t3_providers() {
  [ -f "$T3_SERVER_SETTINGS" ] || return 0
  python3 - "$T3_SERVER_SETTINGS" <<'PY'
import json, sys
from pathlib import Path
try:
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    others = [
        name for name, cfg in (data.get("providerInstances") or {}).items()
        if isinstance(cfg, dict) and cfg.get("enabled") and cfg.get("driver") != "antigravity"
    ]
    if others:
        print(
            f"  [warn] Other enabled T3 Code providers detected ({', '.join(others)}). "
            "Muting T3 Code's global chime silences them too until you re-enable it."
        )
except Exception:
    pass
PY
}

mute_t3_chime() {
  if [ ! -f "$T3_CLIENT_SETTINGS" ]; then
    echo "  [skip] T3 Code client-settings.json not found at $T3_CLIENT_SETTINGS"
    return 0
  fi
  warn_if_t3_running
  warn_other_t3_providers
  python3 - "$T3_CLIENT_SETTINGS" <<'PY'
import json, os, shutil, sys, tempfile
from pathlib import Path

p = Path(sys.argv[1])
bak = Path(f"{p}.bak")
data = json.loads(p.read_text(encoding="utf-8"))
target = data["settings"] if isinstance(data.get("settings"), dict) else data
old = target.get("notificationMode")

if old in (None, "sound"):
    new_mode = "off"
elif old == "notifications-and-sound":
    new_mode = "notifications"
else:
    print(f"  [ok] T3 Code notificationMode is already '{old}' (unchanged)")
    sys.exit(0)

if not bak.exists():
    shutil.copy2(p, bak)

target["notificationMode"] = new_mode
fd, tmp = tempfile.mkstemp(prefix=".client-settings.", suffix=".tmp", dir=str(p.parent))
try:
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    os.replace(tmp, p)
except Exception:
    os.unlink(tmp)
    raise
print(f"  [ok] T3 Code notificationMode: '{old}' -> '{new_mode}' (backup preserved at {bak})")
PY
}

restore_t3_chime() {
  local bak="${T3_CLIENT_SETTINGS}.bak"
  if [ ! -f "$bak" ] || [ ! -f "$T3_CLIENT_SETTINGS" ]; then
    echo "  [skip] No backup found at $bak"
    return 0
  fi
  warn_if_t3_running
  python3 - "$T3_CLIENT_SETTINGS" "$bak" <<'PY'
import json, os, sys, tempfile
from pathlib import Path

p, bak = Path(sys.argv[1]), Path(sys.argv[2])
cur = json.loads(p.read_text(encoding="utf-8"))
old_doc = json.loads(bak.read_text(encoding="utf-8"))
cur_t = cur["settings"] if isinstance(cur.get("settings"), dict) else cur
old_t = old_doc["settings"] if isinstance(old_doc.get("settings"), dict) else old_doc
orig = old_t.get("notificationMode", "sound")
cur_t["notificationMode"] = orig
fd, tmp = tempfile.mkstemp(prefix=".client-settings.", suffix=".tmp", dir=str(p.parent))
try:
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(cur, f, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    os.replace(tmp, p)
except Exception:
    os.unlink(tmp)
    raise
print(f"  [ok] Restored T3 Code notificationMode -> '{orig}'")
PY
}

if [ "$RESTORE_T3" -eq 1 ] && [ "$UNINSTALL" -eq 0 ]; then
  restore_t3_chime
  exit 0
fi

if [ "$UNINSTALL" -eq 1 ]; then
  echo "Uninstalling $PLUGIN_NAME..."
  if [ -n "$WORKSPACE_DIR" ]; then
    rm -rf "${WORKSPACE_DIR:?}/.agents/plugins/${PLUGIN_NAME:?}"
    echo "  Removed $WORKSPACE_DIR/.agents/plugins/$PLUGIN_NAME"
  else
    # If only --agy was passed without --t3, uninstall AGY only
    if [ "$INSTALL_AGY" -eq 1 ] && [ "$EXPLICIT_T3" -eq 0 ]; then
      INSTALL_T3=0
    fi
    if [ "$INSTALL_T3" -eq 1 ] && [ -d "$T3_PROVIDERS_DIR" ]; then
      for profile in "$T3_PROVIDERS_DIR"/*; do
        [ -d "$profile" ] || continue
        if [ -d "$profile/config/plugins/$PLUGIN_NAME" ]; then
          rm -rf "${profile:?}/config/plugins/${PLUGIN_NAME:?}"
          echo "  Removed $profile/config/plugins/$PLUGIN_NAME"
        fi
      done
    fi
    if [ "$INSTALL_AGY" -eq 1 ]; then
      if command -v agy >/dev/null 2>&1; then
        agy plugin uninstall "$PLUGIN_NAME" 2>/dev/null || true
      fi
      if [ -d "$AGY_GLOBAL_PLUGINS/$PLUGIN_NAME" ]; then
        rm -rf "${AGY_GLOBAL_PLUGINS:?}/${PLUGIN_NAME:?}"
        echo "  Removed $AGY_GLOBAL_PLUGINS/$PLUGIN_NAME"
      fi
    fi
    if [ -f "$LOCAL_BIN/warcraft-sound" ]; then
      rm -f "$LOCAL_BIN/warcraft-sound"
      echo "  Removed $LOCAL_BIN/warcraft-sound"
    fi
  fi
  if [ "$RESTORE_T3" -eq 1 ]; then
    restore_t3_chime
  elif [ -f "${T3_CLIENT_SETTINGS}.bak" ]; then
    echo "  Tip: To re-enable T3 Code's built-in chime, run --restore-t3 or change Settings -> General -> Thread notifications."
  fi
  echo "Uninstall complete. Start a new thread (or restart T3 Code) for changes to take effect."
  exit 0
fi

# 1. Configure language/mode (configure.sh automatically fetches the exact needed pack once!)
if [ -n "$LANGS_ARG" ]; then
  "$SCRIPT_DIR/configure.sh" langs "$LANGS_ARG" >/dev/null
  echo "  Configured languages: $LANGS_ARG"
else
  lang_lower="$(printf '%s' "$LANG_ARG" | tr '[:upper:]' '[:lower:]')"
  if [ "$lang_lower" = "all" ]; then
    python3 "$SCRIPT_DIR/fetch.py" --all
    "$SCRIPT_DIR/configure.sh" babylon >/dev/null
    echo "  Configured mode: babylon (all clips downloaded)"
  elif [ "$lang_lower" = "babylon" ] || [ "$lang_lower" = "babel" ] || [ "$lang_lower" = "random" ] || [ "$lang_lower" = "вавилон" ]; then
    "$SCRIPT_DIR/configure.sh" babylon >/dev/null
    echo "  Configured mode: babylon (default — 7 authentic completion languages, no repeats)"
  else
    "$SCRIPT_DIR/configure.sh" lang "$lang_lower" >/dev/null
    echo "  Configured language: $lang_lower"
  fi
fi

if [ -n "$FACTION" ]; then
  "$SCRIPT_DIR/configure.sh" faction "$FACTION" >/dev/null
  echo "  Configured voice: $FACTION"
fi

# 2. Install plugin files
SHIM_TARGET=""
if [ -n "$WORKSPACE_DIR" ]; then
  copy_plugin_to "$WORKSPACE_DIR/.agents/plugins/$PLUGIN_NAME"
  SHIM_TARGET="$WORKSPACE_DIR/.agents/plugins/$PLUGIN_NAME/scripts/configure.sh"
else
  if [ "$INSTALL_T3" -eq 1 ]; then
    if [ -d "$T3_PROVIDERS_DIR" ]; then
      found=0
      for profile in "$T3_PROVIDERS_DIR"/*; do
        [ -d "$profile/config" ] || continue
        copy_plugin_to "$profile/config/plugins/$PLUGIN_NAME"
        SHIM_TARGET="$profile/config/plugins/$PLUGIN_NAME/scripts/configure.sh"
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
    [ -n "$SHIM_TARGET" ] || SHIM_TARGET="$AGY_GLOBAL_PLUGINS/$PLUGIN_NAME/scripts/configure.sh"
  fi
fi

if [ -n "$SHIM_TARGET" ] && [ -z "$WORKSPACE_DIR" ]; then
  install_cli_shim "$SHIM_TARGET"
fi

# 3. Optionally mute T3 Code's built-in chime
if [ "$MUTE_T3" -eq 1 ]; then
  mute_t3_chime
fi

echo ""
echo "Ready! Start a new thread in T3 Code to activate Babylon Mode."
if [ "$QUIET" -eq 0 ]; then
  python3 "$SCRIPT_DIR/play-sound.py" --test || true
fi
echo "Manage anytime with: warcraft-sound test | warcraft-sound list | warcraft-sound langs en,ru | warcraft-sound mute"
