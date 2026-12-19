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
  show                             Print current configuration
  list                             List all 10 languages, 37 voices, quotes, and download status
  babylon [lang1,lang2,...]        Enable Babylon mode (different random language every turn! Alias: вавилон)
  babylon-langs <codes|all>        Restrict Babylon mode to specific languages (e.g. en,ru,zh-cn,de,fr) or 'all'
  lang <code>                      Set language: en | ru | zh-cn | de | fr | cs | ko | es | pt-br | pl | babylon
  faction <name>                   Set voice: human | orc | undead | nightelf | naga | peon | peasant | acolyte | random
  volume <0.0-1.0>                 Set playback volume (default: 0.75)
  cooldown <seconds>               Set minimum seconds between alerts (default: 2.0)
  custom-sound <path>              Use any custom .mp3/.wav/.aiff file (pass "" to clear)
  subagents <on|off>               Play sound for subagents too (default: off)
  enable                           Enable sound alerts
  disable                          Mute sound alerts
  test [lang] [faction]            Play current config, or preview any lang/faction (try: test babylon)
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
    "babylonLanguages": [],
    "babylonNoRepeat": True,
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
elif kind == "json":
    data[key] = json.loads(val)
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
if raw in ("babylon", "babel", "random", "вавилон"):
    print("babylon")
    sys.exit(0)
langs = cat["languages"]
aliases = cat.get("aliases", {})
resolved = raw if raw in langs else aliases.get(raw)
if not resolved or resolved not in langs:
    print(f"Invalid language: {sys.argv[2]}. Supported: {', '.join(langs.keys())}, babylon", file=sys.stderr)
    sys.exit(1)
print(resolved)
PY
}

resolve_lang_list() {
  python3 - "$CATALOG" "$1" <<'PY'
import json, sys
from pathlib import Path

cat = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
raw = sys.argv[2].strip()
if not raw or raw.lower() in ("all", "*"):
    print("[]")
    sys.exit(0)
langs = cat["languages"]
aliases = cat.get("aliases", {})
out = []
for part in raw.split(","):
    tok = part.strip().lower().replace("_", "-")
    if not tok:
        continue
    resolved = tok if tok in langs else aliases.get(tok)
    if not resolved or resolved not in langs:
        print(f"Invalid language in list: {part}. Supported: {', '.join(langs.keys())}", file=sys.stderr)
        sys.exit(1)
    if resolved not in out:
        out.append(resolved)
print(json.dumps(out))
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
      echo '{"enabled": true, "language": "en", "faction": "human", "babylonLanguages": [], "babylonNoRepeat": true, "volume": 0.75, "cooldownSec": 2.0, "notifySubagents": false, "onlyWhenFullyIdle": true, "customSound": ""}'
    fi
    ;;
  list)
    python3 "$SCRIPT_DIR/play-sound.py" --list
    ;;
  babylon|babel|вавилон)
    subset="${1-}"
    if [ -n "$subset" ] && [ "$subset" != "all" ]; then
      json_list="$(resolve_lang_list "$subset")"
      # Download only requested subset
      IFS=',' read -r -a parts <<< "$subset"
      "$SCRIPT_DIR/fetch-sounds.sh" "${parts[@]}"
      update_json "babylonLanguages" "$json_list" "json" >/dev/null
    else
      "$SCRIPT_DIR/fetch-sounds.sh" --all
      update_json "babylonLanguages" "[]" "json" >/dev/null
    fi
    update_json "faction" "random" "str" >/dev/null
    update_json "language" "babylon" "str"
    ;;
  babylon-langs)
    subset="${1:-all}"
    json_list="$(resolve_lang_list "$subset")"
    if [ "$json_list" != "[]" ]; then
      IFS=',' read -r -a parts <<< "$subset"
      "$SCRIPT_DIR/fetch-sounds.sh" "${parts[@]}"
    fi
    update_json "babylonLanguages" "$json_list" "json"
    ;;
  lang|language)
    raw="${1:?Missing language code (en|ru|zh-cn|de|fr|cs|ko|es|pt-br|pl|babylon)}"
    resolved="$(resolve_lang "$raw")"
    if [ "$resolved" = "babylon" ]; then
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
