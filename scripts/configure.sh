#!/usr/bin/env bash
# Configure warcraft-research-complete notification settings (Babylon Mode by default).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
exec python3 - "$SCRIPT_DIR" "$@" <<'PY'
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

script_dir = Path(sys.argv[1])
args = sys.argv[2:]

sys.path.insert(0, str(script_dir))
import importlib.util

spec = importlib.util.spec_from_file_location("play_sound", script_dir / "play-sound.py")
ps = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ps)

catalog = ps.load_catalog()
cfg_path = ps.xdg_config_path()

USAGE = """Usage: warcraft-sound <command> [args]

Babylon Mode (default — different authentic Warcraft III language every turn):
  babylon [lang1,lang2,...]    Enable Babylon Mode (all 7 completion langs, or a subset). Alias: вавилон
  langs <codes|all>            Lowkey option: pick specific languages (1 code = single lang; 2+ = Babylon subset)
  test [lang] [faction]        Play a sound now (try: test babylon)
  list                         List all languages, voices, quotes, and download status

Lowkey tuning:
  lang <code>                  Lock to a single language (en|ru|zh-cn|de|fr|cs|pt-br|ko|es|pl) or 'babylon'
  faction <name>               Set voice (human|orc|undead|nightelf|naga|peon|peasant|acolyte|random)
  volume <0.0-1.0>             Set playback volume (default: 0.75)
  cooldown <seconds>           Minimum seconds between alerts (default: 2.0)
  custom-sound <path>          Use any local .wav/.mp3/.aiff file (pass "" to clear)
  include-ready <on|off>       Include bonus unit-ready clips (ko/es/pl/de-orc/cs-orc) in Babylon pool
  subagents <on|off>           Also notify on subagent stops (default: off)
  enable / disable (mute)      Turn audio alerts on or off
  show                         Print current configuration
"""


def read_existing_config() -> dict:
    data = dict(ps.DEFAULT_CONFIG)
    if not cfg_path.is_file():
        return data
    try:
        loaded = json.loads(cfg_path.read_text(encoding="utf-8"))
        if not isinstance(loaded, dict):
            raise ValueError("config root must be a JSON object")
        data.update(loaded)
        return data
    except Exception as exc:
        print(f"Error: {cfg_path} contains invalid JSON ({exc}). Fix or remove it before updating.", file=sys.stderr)
        sys.exit(1)


def save_config(data: dict) -> None:
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".config.", suffix=".tmp", dir=str(cfg_path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False, allow_nan=False)
            f.write("\n")
        os.replace(tmp_name, cfg_path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    print(json.dumps(data, indent=2, ensure_ascii=False))


def run_fetch(targets: list[str], *, include_ready: bool = False) -> None:
    cmd = [sys.executable, str(script_dir / "fetch.py")]
    if include_ready:
        cmd.append("--include-ready")
    cmd.extend(targets)
    res = subprocess.run(cmd)
    if res.returncode != 0:
        sys.exit(res.returncode)


def parse_bool(raw: str) -> bool:
    low = raw.strip().lower()
    if low in ("1", "true", "on", "yes"):
        return True
    if low in ("0", "false", "off", "no"):
        return False
    print(f"Invalid boolean '{raw}'. Expected on/off or true/false.", file=sys.stderr)
    sys.exit(1)


def parse_lang_list(raw: str) -> list[str]:
    cleaned = raw.strip()
    if not cleaned or cleaned.lower() in ("all", "*"):
        return []
    out: list[str] = []
    for part in cleaned.split(","):
        tok = part.strip()
        if not tok:
            continue
        resolved = ps.normalize_lang(tok, catalog, strict=True)
        if not resolved or resolved == "babylon":
            valid = ", ".join(catalog["languages"].keys())
            print(f"Invalid language '{tok}'. Supported: {valid}", file=sys.stderr)
            sys.exit(1)
        if resolved not in out:
            out.append(resolved)
    return out


cmd = args[0].lower() if args else "show"
rest = args[1:]

if cmd in ("-h", "--help", "help"):
    print(USAGE)
    sys.exit(0)

if cmd == "show":
    if cfg_path.is_file():
        print(cfg_path.read_text(encoding="utf-8").rstrip())
    else:
        print(f"Using defaults (no config file yet at {cfg_path}):")
        print(json.dumps(ps.DEFAULT_CONFIG, indent=2, ensure_ascii=False))
    sys.exit(0)

if cmd == "list":
    sys.exit(ps.run_cli_list(catalog))

if cmd == "test":
    sys.exit(ps.run_cli_test(rest, catalog))

if cmd in ("babylon", "babel", "вавилон"):
    data = read_existing_config()
    subset = parse_lang_list(rest[0]) if rest else []
    if subset:
        run_fetch(subset, include_ready=True)
        data["babylonLanguages"] = subset
    else:
        run_fetch(["babylon"], include_ready=bool(data.get("includeReady", False)))
        data["babylonLanguages"] = []
    data["language"] = "babylon"
    data["faction"] = "random"
    save_config(data)
    sys.exit(0)

if cmd in ("langs", "babylon-langs"):
    if not rest:
        print("Missing language list (e.g. 'en,ru,zh-cn', 'ru', or 'all').", file=sys.stderr)
        sys.exit(1)
    data = read_existing_config()
    subset = parse_lang_list(rest[0])
    if not subset:
        run_fetch(["babylon"], include_ready=bool(data.get("includeReady", False)))
        data["language"] = "babylon"
        data["babylonLanguages"] = []
        data["faction"] = "random"
    elif len(subset) == 1:
        run_fetch(subset, include_ready=True)
        data["language"] = subset[0]
        data["babylonLanguages"] = []
    else:
        run_fetch(subset, include_ready=True)
        data["language"] = "babylon"
        data["babylonLanguages"] = subset
        data["faction"] = "random"
    save_config(data)
    sys.exit(0)

if cmd in ("lang", "language"):
    if not rest:
        print("Missing language code (babylon | en | ru | zh-cn | de | fr | cs | pt-br | ko | es | pl).", file=sys.stderr)
        sys.exit(1)
    resolved = ps.normalize_lang(rest[0], catalog, strict=True)
    if not resolved:
        valid = ", ".join(catalog["languages"].keys())
        print(f"Invalid language '{rest[0]}'. Supported: babylon, {valid}", file=sys.stderr)
        sys.exit(1)
    data = read_existing_config()
    if resolved == "babylon":
        run_fetch(["babylon"], include_ready=bool(data.get("includeReady", False)))
        data["language"] = "babylon"
        data["babylonLanguages"] = []
        data["faction"] = "random"
    else:
        run_fetch([resolved], include_ready=True)
        data["language"] = resolved
    save_config(data)
    sys.exit(0)

if cmd in ("faction", "voice"):
    if not rest:
        print("Missing voice name.", file=sys.stderr)
        sys.exit(1)
    all_voices = {"random"}
    for lmeta in catalog["languages"].values():
        all_voices.update(lmeta["voices"].keys())
    val = rest[0].strip().lower()
    if val not in all_voices:
        print(f"Invalid voice '{rest[0]}'. Supported: {', '.join(sorted(all_voices))}", file=sys.stderr)
        sys.exit(1)
    data = read_existing_config()
    data["faction"] = val
    save_config(data)
    sys.exit(0)

if cmd == "volume":
    if not rest:
        print("Missing volume (0.0 - 1.0).", file=sys.stderr)
        sys.exit(1)
    try:
        v = float(rest[0])
        if not math.isfinite(v) or not (0.0 <= v <= 1.0):
            raise ValueError
    except ValueError:
        print(f"Invalid volume '{rest[0]}'. Must be a finite number between 0.0 and 1.0.", file=sys.stderr)
        sys.exit(1)
    data = read_existing_config()
    data["volume"] = round(v, 3)
    save_config(data)
    sys.exit(0)

if cmd == "cooldown":
    if not rest:
        print("Missing cooldown in seconds.", file=sys.stderr)
        sys.exit(1)
    try:
        c = float(rest[0])
        if not math.isfinite(c) or not (0.0 <= c <= 3600.0):
            raise ValueError
    except ValueError:
        print(f"Invalid cooldown '{rest[0]}'. Must be between 0.0 and 3600.0.", file=sys.stderr)
        sys.exit(1)
    data = read_existing_config()
    data["cooldownSec"] = round(c, 3)
    save_config(data)
    sys.exit(0)

if cmd == "custom-sound":
    p = rest[0].strip() if rest else ""
    if p and not Path(p).expanduser().is_file():
        print(f"Warning: file does not exist yet: {p}", file=sys.stderr)
    data = read_existing_config()
    data["customSound"] = p
    save_config(data)
    sys.exit(0)

if cmd == "include-ready":
    if not rest:
        print("Missing on|off.", file=sys.stderr)
        sys.exit(1)
    val = parse_bool(rest[0])
    data = read_existing_config()
    data["includeReady"] = val
    if val:
        run_fetch(["all"], include_ready=True)
    save_config(data)
    sys.exit(0)

if cmd == "subagents":
    if not rest:
        print("Missing on|off.", file=sys.stderr)
        sys.exit(1)
    data = read_existing_config()
    data["notifySubagents"] = parse_bool(rest[0])
    save_config(data)
    sys.exit(0)

if cmd == "enable":
    data = read_existing_config()
    data["enabled"] = True
    save_config(data)
    sys.exit(0)

if cmd in ("disable", "mute"):
    data = read_existing_config()
    data["enabled"] = False
    save_config(data)
    sys.exit(0)

print(f"Unknown command: {cmd}\n", file=sys.stderr)
print(USAGE, file=sys.stderr)
sys.exit(1)
PY
