#!/usr/bin/env bash
# Configure warcraft-research-complete notification settings.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
CATALOG="$SCRIPT_DIR/catalog.json"
CONFIG_FILE="${WARCRAFT_NOTIFY_CONFIG:-${XDG_CONFIG_HOME:-$HOME/.config}/warcraft-research-complete/config.json}"

usage() {
  cat <<'EOF'
Usage: configure.sh <command> [args]

Commands:
  show                         Print current configuration
  list                         List all 9 languages, voices, quotes, and download status
  lang <code>                  Set language: en | ru | de | fr | cs | pt-br | es | pl | ko | random
  faction <name>               Set voice: human | orc | undead | nightelf | naga | peon | peasant | acolyte | random
  volume <0.0-1.0>             Set playback volume (default: 0.75)
  cooldown <seconds>           Set minimum seconds between alerts (default: 2.0)
  custom-sound <path>          Use any custom .mp3/.wav/.aiff file (pass "" to clear)
  subagents <on|off>           Play sound for subagents too (default: off)
  enable                       Enable sound alerts
  disable                      Mute sound alerts
  test [lang] [faction]        Play the current (or specified) language/faction sound now
EOF
}

update_json() {
  local key="$1"
  local val="$2"
  local kind="$3"
  mkdir -p "$(dirname "$CONFIG_FILE")"
  python3 - "$CONFIG_FILE" "$key" "$val" "$kind" <<'PY'
import json, sys
from pathlib import Path

path = Path(sys.argv[1])
key, val, kind = sys.argv[2], sys.argv[3], sys.argv[4]

defaults = {
    "enabled": True,
    "language": "en",
    "faction": "human",
    "volume": 0.75,
    "cooldownSec": 2.0,
    "notifySubagents": False,
    "onlyWhenFullyIdle": True,
    "customSound": "",
}

data = dict(defaults)
if path.is_file():
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            data.update(loaded)
    except Exception:
        pass

if kind == "bool":
    data[key] = val.lower() in ("1", "true", "on", "yes")
elif kind == "float":
    data[key] = float(val)
else:
    data[key] = val

path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(data, indent=2, ensure_ascii=False))
PY
}

resolve_lang() {
  python3 - "$CATALOG" "$1" <<'PY'
import json, sys
from pathlib import Path

cat = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
raw = sys.argv[2].strip().lower().replace("_", "-")
if raw == "random":
    print("random")
    sys.exit(0)
langs = cat["languages"]
aliases = cat.get("aliases", {})
resolved = raw if raw in langs else aliases.get(raw)
if not resolved or resolved not in langs:
    print(f"Invalid language: {sys.argv[2]}. Supported: {', '.join(langs.keys())}, random", file=sys.stderr)
    sys.exit(1)
print(resolved)
PY
}

cmd="${1:-show}"
shift || true

case "$cmd" in
  show)
    if [ -f "$CONFIG_FILE" ]; then
      cat "$CONFIG_FILE"
    else
      echo "Using defaults (no config file yet at $CONFIG_FILE):"
      echo '{"enabled": true, "language": "en", "faction": "human", "volume": 0.75, "cooldownSec": 2.0, "notifySubagents": false, "onlyWhenFullyIdle": true, "customSound": ""}'
    fi
    ;;
  list)
    python3 "$SCRIPT_DIR/play-sound.py" --list
    ;;
  lang|language)
    raw="${1:?Missing language code (en|ru|de|fr|cs|pt-br|es|pl|ko|random)}"
    resolved="$(resolve_lang "$raw")"
    if [ "$resolved" = "random" ]; then
      "$SCRIPT_DIR/fetch-sounds.sh" --all
    else
      "$SCRIPT_DIR/fetch-sounds.sh" "$resolved"
    fi
    update_json "language" "$resolved" "str"
    ;;
  faction|voice)
    f="${1:?Missing voice (human|orc|undead|nightelf|naga|peon|peasant|acolyte|random)}"
    case "$f" in
      human|orc|undead|nightelf|naga|peon|peasant|acolyte|random) ;;
      *) echo "Invalid voice: $f" >&2; exit 1 ;;
    esac
    update_json "faction" "$f" "str"
    ;;
  volume)
    v="${1:?Missing volume (0.0 - 1.0)}"
    update_json "volume" "$v" "float"
    ;;
  cooldown)
    c="${1:?Missing cooldown in seconds}"
    update_json "cooldownSec" "$c" "float"
    ;;
  custom-sound)
    p="${1-}"
    update_json "customSound" "$p" "str"
    ;;
  subagents)
    s="${1:?Missing on|off}"
    update_json "notifySubagents" "$s" "bool"
    ;;
  enable)
    update_json "enabled" "true" "bool"
    ;;
  disable|mute)
    update_json "enabled" "false" "bool"
    ;;
  test)
    python3 "$SCRIPT_DIR/play-sound.py" --test "$@"
    ;;
  -h|--help|help)
    usage
    ;;
  *)
    usage >&2
    exit 1
    ;;
esac
