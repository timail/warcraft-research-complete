#!/usr/bin/env python3
"""Unified `warcraft-sound` CLI for warcraft-research-complete (Babylon Mode)."""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import wrc_adapters as adapters  # noqa: E402
import wrc_core as core  # noqa: E402

USAGE = """Usage: warcraft-sound <command> [args]

Babylon Mode (default — different authentic Warcraft III language every turn):
  babylon [lang1,lang2,...]    Enable Babylon Mode (all 7 completion langs, or a subset). Alias: вавилон
  langs <codes|all>            Lowkey option: pick specific languages (1 code = single lang; 2+ = Babylon subset)
  test [lang] [faction]        Play a sound now (ignores cooldown & quietOnCalls; try: test babylon)
  play [--source <name>]       Universal trigger (respects enabled, snooze, quietOnCalls & cooldown)
  list                         List all languages, voices, quotes, and download status

Multi-provider setup & management:
  install [options]            Install core app, download clips & wire T3/OpenCode/Claude/Codex/Cursor/Antigravity
  sync [--dry-run] [--quiet]   Auto-wire newly installed providers & T3 profiles (no git re-clone needed)
  doctor [--fix]               Diagnose Python, audio, clips, hooks, Codex config.toml & T3 coverage
  shell-hook <zsh|fish>        Print opt-in shell hook for long commands (--min-seconds 30; no rc edits)
  import <dir>                 Import local SHA-256-matched Warcraft III audio clips offline (zero network)
  uninstall [--restore-t3]     Surgically remove managed hooks, plugin files, core app & shim

Daily-driver & lowkey tuning:
  snooze [30m|1h|off|status]   Temporarily pause alerts (default: 30m) and auto-resume when timer ends
  quiet-on-calls <on|off>      Auto-skip alerts while microphone is active (default: on; 0 macOS TCC prompts)
  lang <code>                  Lock to a single language (en|ru|zh-cn|de|fr|cs|pt-br|ko|es|pl) or 'babylon'
  faction <name>               Set voice (human|orc|undead|nightelf|naga|peon|peasant|acolyte|random)
  volume <0.0-1.0>             Set playback volume (default: 0.75)
  cooldown <seconds>           Minimum seconds between alerts (default: 2.0)
  custom-sound <path>          Use any local .wav/.mp3/.aiff file (pass "" to clear)
  include-ready <on|off>       Include bonus unit-ready clips (ko/es/pl/de-orc/cs-orc) in Babylon pool
  auto-fetch <on|off>          Allow hooks to fetch missing clips in background (default: on; off for air-gapped)
  subagents <on|off>           Also notify on subagent stops (default: off)
  enable / disable (mute)      Turn audio alerts on or off
  show / --version             Print current configuration or installed version
"""


def _read_config_or_exit() -> dict:
    cfg_path = core.xdg_config_path()
    try:
        return core.read_existing_config_strict(cfg_path)
    except Exception as exc:
        print(
            f"Error: {cfg_path} contains invalid JSON ({exc}). Fix or remove it before updating.",
            file=sys.stderr,
        )
        raise SystemExit(1)


def _save_and_print(data: dict) -> None:
    core.save_config(data)
    print(json.dumps(data, indent=2, ensure_ascii=False))


def _run_fetch(targets: list[str], *, include_ready: bool = False) -> None:
    cmd = [sys.executable, str(SCRIPT_DIR / "fetch.py")]
    if include_ready:
        cmd.append("--include-ready")
    cmd.append("--")
    cmd.extend(targets)
    # Send fetch progress to stderr so stdout remains clean parseable JSON on config commands.
    res = subprocess.run(cmd, stdout=sys.stderr)
    if res.returncode != 0:
        raise SystemExit(res.returncode)


def _parse_bool(raw: str) -> bool:
    low = raw.strip().lower()
    if low in ("1", "true", "on", "yes"):
        return True
    if low in ("0", "false", "off", "no"):
        return False
    print(f"Invalid boolean '{raw}'. Expected on/off or true/false.", file=sys.stderr)
    raise SystemExit(1)


def _parse_lang_list(raw: str, catalog: dict, *, allow_empty_all: bool = False) -> list[str]:
    cleaned = raw.strip()
    if cleaned.lower() in ("all", "*"):
        return []
    if not cleaned:
        if allow_empty_all:
            return []
        print("Empty language list. Example: 'en,ru,zh-cn', 'ru', or 'all'.", file=sys.stderr)
        raise SystemExit(1)
    out: list[str] = []
    for part in cleaned.split(","):
        tok = part.strip()
        if not tok:
            continue
        resolved = core.normalize_lang(tok, catalog, strict=True)
        if not resolved or resolved == "babylon":
            valid = ", ".join(catalog["languages"].keys())
            print(f"Invalid language '{tok}'. Supported: {valid}", file=sys.stderr)
            raise SystemExit(1)
        if resolved not in out:
            out.append(resolved)
    if not out:
        print("Empty language list. Example: 'en,ru,zh-cn', 'ru', or 'all'.", file=sys.stderr)
        raise SystemExit(1)
    return out


def _cmd_play(rest: list[str]) -> int:
    source = "cli"
    lang_override: str | None = None
    faction_override: str | None = None
    is_subagent = False

    i = 0
    while i < len(rest):
        tok = rest[i]
        if tok == "--source":
            if i + 1 >= len(rest) or not rest[i + 1].strip():
                print("Error: Missing value for --source", file=sys.stderr)
                return 1
            source = rest[i + 1]
            i += 2
        elif tok.startswith("--source="):
            val = tok.split("=", 1)[1].strip()
            if not val:
                print("Error: Missing value for --source", file=sys.stderr)
                return 1
            source = val
            i += 1
        elif tok == "--lang":
            if i + 1 >= len(rest) or not rest[i + 1].strip():
                print("Error: Missing value for --lang", file=sys.stderr)
                return 1
            lang_override = rest[i + 1]
            i += 2
        elif tok.startswith("--lang="):
            val = tok.split("=", 1)[1].strip()
            if not val:
                print("Error: Missing value for --lang", file=sys.stderr)
                return 1
            lang_override = val
            i += 1
        elif tok == "--faction":
            if i + 1 >= len(rest) or not rest[i + 1].strip():
                print("Error: Missing value for --faction", file=sys.stderr)
                return 1
            faction_override = rest[i + 1]
            i += 2
        elif tok.startswith("--faction="):
            val = tok.split("=", 1)[1].strip()
            if not val:
                print("Error: Missing value for --faction", file=sys.stderr)
                return 1
            faction_override = val
            i += 1
        elif tok == "--subagent":
            is_subagent = True
            i += 1
        elif tok in ("-h", "--help"):
            print("Usage: warcraft-sound play [--source <name>] [--lang <code>] [--faction <name>] [--subagent]")
            return 0
        else:
            print(f"Unknown option for play: {tok}", file=sys.stderr)
            return 1

    return adapters.handle_hook(
        source,
        is_subagent=is_subagent,
        read_stdin=False,
        lang_override=lang_override,
        faction_override=faction_override,
    )


def _cmd_sync(rest: list[str]) -> int:
    import wrc_install as installer

    dry_run = False
    quiet = False
    only_targets: set[str] = set()
    skip_targets: set[str] = set()
    i = 0
    try:
        while i < len(rest):
            tok = rest[i]
            if tok == "--dry-run":
                dry_run = True
                i += 1
            elif tok == "--quiet":
                quiet = True
                i += 1
            elif tok == "--only":
                if i + 1 >= len(rest) or not rest[i + 1].strip():
                    raise ValueError("Missing value for --only")
                only_targets |= installer._parse_target_csv(rest[i + 1])
                i += 2
            elif tok.startswith("--only="):
                only_targets |= installer._parse_target_csv(tok.split("=", 1)[1])
                i += 1
            elif tok == "--skip":
                if i + 1 >= len(rest) or not rest[i + 1].strip():
                    raise ValueError("Missing value for --skip")
                skip_targets |= installer._parse_target_csv(rest[i + 1])
                i += 2
            elif tok.startswith("--skip="):
                skip_targets |= installer._parse_target_csv(tok.split("=", 1)[1])
                i += 1
            elif tok in ("-h", "--help"):
                print("Usage: warcraft-sound sync [--only <csv>] [--skip <csv>] [--dry-run] [--quiet]")
                return 0
            else:
                raise ValueError(f"Unknown option for sync: {tok}")
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    # Prefer a source root that contains adapters/ so running from an older T3 plugin copy never drops OpenCode.
    app_dir = core.xdg_app_dir()
    if (core.PLUGIN_ROOT / "adapters" / "opencode" / f"{core.PLUGIN_NAME}.js").is_file():
        src_root = core.PLUGIN_ROOT
    elif (app_dir / "adapters" / "opencode" / f"{core.PLUGIN_NAME}.js").is_file():
        src_root = app_dir
    else:
        src_root = core.PLUGIN_ROOT

    selected, explicit = installer._resolve_requested_targets(set(), only_targets, skip_targets, False)
    return installer.run_install_or_sync(
        src_root,
        selected=selected,
        explicit=explicit,
        quiet=quiet,
        dry_run=dry_run,
        configure_audio=False,
        silent_output=quiet,
    )


def _cmd_doctor(rest: list[str]) -> int:
    import wrc_install as installer

    fix = False
    for tok in rest:
        if tok == "--fix":
            fix = True
        elif tok in ("-h", "--help"):
            print("Usage: warcraft-sound doctor [--fix]")
            return 0
        else:
            print(f"Unknown option for doctor: {tok}", file=sys.stderr)
            return 1
    return installer.run_doctor(fix=fix)


def _cmd_install(rest: list[str]) -> int:
    import wrc_install as installer

    return installer.main(rest, uninstall_mode=False, prog="warcraft-sound install")


def _cmd_uninstall(rest: list[str]) -> int:
    import wrc_install as installer

    return installer.main(rest, uninstall_mode=True)


_SHELL_DENYLIST = (
    "vim|nvim|vi|nano|emacs|hx|helix|less|more|man|ssh|mosh|tmux|screen|"
    "top|htop|btop|claude|codex|opencode|agy|cursor|cursor-agent|pi|gemini|"
    "ipython|irb|pry|psql|mysql|sqlite3|fzf|watch|tail|fg|bg"
)


def _cmd_shell_hook(rest: list[str]) -> int:
    shell = ""
    min_sec = 30
    i = 0
    while i < len(rest):
        tok = rest[i]
        if tok in ("-h", "--help"):
            print("Usage: warcraft-sound shell-hook <zsh|fish> [--min-seconds <N>]")
            print('  zsh:  eval "$(warcraft-sound shell-hook zsh --min-seconds 30)"')
            print("  fish: warcraft-sound shell-hook fish --min-seconds 30 | source")
            return 0
        if tok in ("--min-seconds", "--min"):
            if i + 1 >= len(rest):
                print(f"Error: Missing value for {tok}", file=sys.stderr)
                return 1
            try:
                min_sec = int(rest[i + 1])
                if min_sec < 1 or min_sec > 86400:
                    raise ValueError
            except ValueError:
                print(f"Error: Invalid --min-seconds '{rest[i + 1]}' (expected 1..86400).", file=sys.stderr)
                return 1
            i += 2
        elif tok.startswith("--min-seconds=") or tok.startswith("--min="):
            val = tok.split("=", 1)[1]
            try:
                min_sec = int(val)
                if min_sec < 1 or min_sec > 86400:
                    raise ValueError
            except ValueError:
                print(f"Error: Invalid --min-seconds '{val}' (expected 1..86400).", file=sys.stderr)
                return 1
            i += 1
        elif not shell and tok.lower() in ("zsh", "fish"):
            shell = tok.lower()
            i += 1
        else:
            print(f"Error: Expected shell 'zsh' or 'fish' (got '{tok}').", file=sys.stderr)
            return 1

    if not shell:
        print("Error: Specify shell: 'warcraft-sound shell-hook zsh' or 'warcraft-sound shell-hook fish'.", file=sys.stderr)
        return 1

    if shell == "zsh":
        print(
            f"""# warcraft-research-complete opt-in zsh hook (long commands >= {min_sec}s)
# Add to ~/.zshrc:  eval "$(warcraft-sound shell-hook zsh --min-seconds {min_sec})"
autoload -Uz add-zsh-hook
_wrc_min_seconds={min_sec}
_wrc_cmd_start=-1
_wrc_cmd_word=""
_wrc_preexec() {{
  emulate -L zsh
  _wrc_cmd_start=$SECONDS
  local words=(${{(z)1}})
  _wrc_cmd_word=""
  local w raw in_wrapper=0
  for raw in "${{words[@]}}"; do
    w="${{(Q)raw}}"
    if (( in_wrapper )) && [[ "$w" == -* ]]; then
      continue
    fi
    case "$w" in
      *=*) continue ;;
      sudo|env|time|command|builtin|exec|noglob|nocorrect) in_wrapper=1; continue ;;
      *) _wrc_cmd_word="${{w##*/}}"; break ;;
    esac
  done
}}
_wrc_precmd() {{
  emulate -L zsh
  (( _wrc_cmd_start >= 0 )) || return 0
  local elapsed=$(( SECONDS - _wrc_cmd_start ))
  local cmd="$_wrc_cmd_word"
  _wrc_cmd_start=-1
  _wrc_cmd_word=""
  (( elapsed >= _wrc_min_seconds )) || return 0
  case "$cmd" in
    ""|{_SHELL_DENYLIST}) return 0 ;;
  esac
  command -v warcraft-sound >/dev/null 2>&1 && (warcraft-sound play --source shell >/dev/null 2>&1 &!)
}}
add-zsh-hook -d preexec _wrc_preexec 2>/dev/null || true
add-zsh-hook -d precmd _wrc_precmd 2>/dev/null || true
add-zsh-hook preexec _wrc_preexec
add-zsh-hook precmd _wrc_precmd"""
        )
        return 0

    min_ms = min_sec * 1000
    fish_deny = " ".join(_SHELL_DENYLIST.split("|"))
    print(
        f"""# warcraft-research-complete opt-in fish hook (long commands >= {min_sec}s)
# Add to ~/.config/fish/config.fish:  warcraft-sound shell-hook fish --min-seconds {min_sec} | source
function _wrc_postexec --on-event fish_postexec
  test -n "$CMD_DURATION"; and test "$CMD_DURATION" -ge {min_ms}; or return
  set -l cmd ""
  set -l in_wrapper 0
  for w in (string match -ra '\\S+' -- $argv[1])
    set w (string trim -c "'\\"" -- $w)
    if test $in_wrapper -eq 1; and string match -q -- '-*' $w
      continue
    end
    if string match -qr '^[A-Za-z_][A-Za-z0-9_]*=' -- $w
      continue
    end
    if contains -- $w sudo env time command builtin exec
      set in_wrapper 1
      continue
    end
    set cmd (string replace -r '.*/' '' -- $w)
    break
  end
  test -z "$cmd"; and return
  if contains -- $cmd {fish_deny}
    return
  end
  if type -q warcraft-sound
    warcraft-sound play --source shell >/dev/null 2>&1 &
    set -l _wrc_pid $last_pid
    and disown $_wrc_pid 2>/dev/null
  end
end"""
    )
    return 0


def _cmd_snooze(rest: list[str]) -> int:
    import time as _time

    if len(rest) > 1:
        print("Usage: warcraft-sound snooze [30m|1h|1h30m|90s|off|status]", file=sys.stderr)
        return 1
    arg = rest[0].strip().lower() if rest else "30m"
    if arg in ("-h", "--help"):
        print("Usage: warcraft-sound snooze [30m|1h|1h30m|90s|off|status]")
        return 0
    if arg in ("status", "show"):
        rem = core.read_snooze_remaining()
        if rem > 0:
            mins = max(1, int(round(rem / 60.0)))
            until_str = _time.strftime("%H:%M", _time.localtime(_time.time() + rem))
            print(f"Snoozed until {until_str} (~{mins}m remaining). Run 'warcraft-sound snooze off' to resume.")
        else:
            print("Not snoozed (alerts active).")
        return 0
    if arg in ("off", "0", "resume", "cancel", "clear"):
        try:
            core.set_snooze(None)
        except Exception as exc:
            print(f"Error clearing snooze: {exc}", file=sys.stderr)
            return 1
        print("Snooze cleared — Warcraft alerts resumed.")
        return 0
    try:
        secs = core.parse_duration_seconds(arg)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    try:
        until = core.set_snooze(secs)
    except Exception as exc:
        print(f"Error saving snooze state: {exc}", file=sys.stderr)
        return 1
    until_str = _time.strftime("%H:%M", _time.localtime(until))
    print(f"Snoozed Warcraft alerts until {until_str} ({arg}). Run 'warcraft-sound snooze off' to resume early.")
    return 0


def _sha256_regular_file(path: Path, max_bytes: int) -> tuple[str, bytes] | None:
    """Safely open a regular file with O_NOFOLLOW, enforce max_bytes, and return (sha256, data)."""
    import hashlib
    import os
    import stat

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(str(path), flags)
    except OSError:
        return None
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size > max_bytes:
            return None
        chunks: list[bytes] = []
        total = 0
        h = hashlib.sha256()
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                return None
            h.update(chunk)
            chunks.append(chunk)
        return h.hexdigest(), b"".join(chunks)
    except OSError:
        return None
    finally:
        try:
            os.close(fd)
        except OSError:
            pass


def _cmd_import(rest: list[str], catalog: dict) -> int:
    import os
    import tempfile

    if len(rest) != 1 or rest[0] in ("-h", "--help"):
        print("Usage: warcraft-sound import <directory>")
        print("Recursively scans <directory> for .wav/.mp3 files matching catalog.json SHA-256 hashes and installs them offline.")
        return 0 if rest and rest[0] in ("-h", "--help") else 1

    try:
        src_dir = Path(rest[0]).expanduser().resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        print(f"Error: Cannot access directory '{rest[0]}': {exc}", file=sys.stderr)
        return 1
    if not src_dir.is_dir():
        print(f"Error: Not a directory: {src_dir}", file=sys.stderr)
        return 1

    sha_index: dict[str, list[tuple[str, str, dict]]] = {}
    for lcode, lmeta in catalog.get("languages", {}).items():
        for vkey, vmeta in lmeta.get("voices", {}).items():
            sha = str(vmeta.get("sha256") or "").lower()
            if sha:
                sha_index.setdefault(sha, []).append((lcode, vkey, vmeta))

    sounds_dir = core.xdg_sounds_dir()
    sounds_dir.mkdir(parents=True, exist_ok=True)
    max_bytes = 5 * 1024 * 1024
    imported = 0
    already = 0
    unmatched = 0
    errors = 0

    for root, _, files in os.walk(src_dir, followlinks=False):
        for name in sorted(files):
            p = Path(root) / name
            if p.suffix.lower() not in (".wav", ".mp3", ".ogg", ".aiff"):
                continue
            read_res = _sha256_regular_file(p, max_bytes)
            if read_res is None:
                continue
            digest, payload = read_res

            matches = sha_index.get(digest)
            if not matches:
                unmatched += 1
                continue
            for lcode, vkey, vmeta in matches:
                fname = str(vmeta.get("file") or "")
                if not fname or "/" in fname or "\\" in fname or fname in (".", ".."):
                    errors += 1
                    continue
                ldir = sounds_dir / lcode
                dest = ldir / fname
                try:
                    ldir.mkdir(parents=True, exist_ok=True)
                    if dest.is_file():
                        existing = _sha256_regular_file(dest, max_bytes)
                        if existing is not None and existing[0] == digest:
                            already += 1
                            continue
                    fd, tmp_name = tempfile.mkstemp(prefix=f".{dest.name}.", suffix=".tmp", dir=str(ldir))
                    try:
                        with os.fdopen(fd, "wb") as out:
                            out.write(payload)
                        os.chmod(tmp_name, 0o644)
                        os.replace(tmp_name, dest)
                        imported += 1
                        print(f"  [import] {lcode}/{vkey} <- {p.name}")
                    except Exception:
                        try:
                            os.unlink(tmp_name)
                        except OSError:
                            pass
                        raise
                except OSError as exc:
                    errors += 1
                    print(f"  [err] {lcode}/{vkey}: {exc}", file=sys.stderr)

    print(f"Done: {imported} clip(s) imported, {already} already cached, {unmatched} non-catalog audio file(s) skipped.")
    return 1 if errors and imported == 0 and already == 0 else 0


def _read_version() -> str:
    manifest = core.PLUGIN_ROOT / "plugin.json"
    if manifest.is_file():
        try:
            ver = json.loads(manifest.read_text(encoding="utf-8")).get("version")
            if isinstance(ver, str) and ver.strip():
                return ver.strip()
        except Exception:
            pass
    return "unknown"


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    cmd = args[0].lower() if args else "show"
    rest = args[1:]

    if cmd in ("-h", "--help", "help"):
        print(USAGE)
        return 0
    if cmd in ("-v", "--version", "version"):
        print(f"warcraft-sound {_read_version()}")
        return 0

    if cmd == "install":
        return _cmd_install(rest)
    if cmd == "play":
        return _cmd_play(rest)
    if cmd == "sync":
        return _cmd_sync(rest)
    if cmd == "doctor":
        return _cmd_doctor(rest)
    if cmd == "uninstall":
        return _cmd_uninstall(rest)
    if cmd == "snooze":
        return _cmd_snooze(rest)
    if cmd == "shell-hook":
        return _cmd_shell_hook(rest)

    catalog = core.load_catalog()
    cfg_path = core.xdg_config_path()

    if cmd == "import":
        return _cmd_import(rest, catalog)

    if cmd == "show":
        if cfg_path.is_file():
            print(cfg_path.read_text(encoding="utf-8").rstrip())
        else:
            print(f"Using defaults (no config file yet at {cfg_path}):")
            print(json.dumps(core.DEFAULT_CONFIG, indent=2, ensure_ascii=False))
        return 0

    if cmd == "list":
        return core.run_cli_list(catalog)

    if cmd == "test":
        return core.run_cli_test(rest, catalog)

    if cmd in ("babylon", "babel", "вавилон"):
        if len(rest) > 1:
            print("Too many arguments. Pass comma-separated languages, e.g. 'warcraft-sound babylon en,ru,zh-cn'.", file=sys.stderr)
            return 1
        data = _read_config_or_exit()
        subset = _parse_lang_list(rest[0], catalog, allow_empty_all=False) if rest else []
        if subset:
            _run_fetch(subset, include_ready=True)
            data["babylonLanguages"] = subset
        else:
            _run_fetch(["babylon"], include_ready=bool(data.get("includeReady", False)))
            data["babylonLanguages"] = []
        data["language"] = "babylon"
        data["faction"] = "random"
        _save_and_print(data)
        return 0

    if cmd in ("langs", "babylon-langs"):
        if len(rest) != 1:
            print("Expected one comma-separated language list (e.g. 'en,ru,zh-cn', 'ru', or 'all').", file=sys.stderr)
            return 1
        data = _read_config_or_exit()
        subset = _parse_lang_list(rest[0], catalog, allow_empty_all=False)
        if not subset:
            _run_fetch(["babylon"], include_ready=bool(data.get("includeReady", False)))
            data["language"] = "babylon"
            data["babylonLanguages"] = []
            data["faction"] = "random"
        elif len(subset) == 1:
            _run_fetch(subset, include_ready=True)
            data["language"] = subset[0]
            data["babylonLanguages"] = []
        else:
            _run_fetch(subset, include_ready=True)
            data["language"] = "babylon"
            data["babylonLanguages"] = subset
            data["faction"] = "random"
        _save_and_print(data)
        return 0

    if cmd in ("lang", "language"):
        if len(rest) != 1:
            print("Expected one language code (babylon | en | ru | zh-cn | de | fr | cs | pt-br | ko | es | pl).", file=sys.stderr)
            return 1
        resolved = core.normalize_lang(rest[0], catalog, strict=True)
        if not resolved:
            valid = ", ".join(catalog["languages"].keys())
            print(f"Invalid language '{rest[0]}'. Supported: babylon, {valid}", file=sys.stderr)
            return 1
        data = _read_config_or_exit()
        if resolved == "babylon":
            _run_fetch(["babylon"], include_ready=bool(data.get("includeReady", False)))
            data["language"] = "babylon"
            data["babylonLanguages"] = []
            data["faction"] = "random"
        else:
            _run_fetch([resolved], include_ready=True)
            data["language"] = resolved
        _save_and_print(data)
        return 0

    if cmd in ("faction", "voice"):
        if len(rest) != 1:
            print("Expected one voice name.", file=sys.stderr)
            return 1
        all_voices = {"random"}
        for lmeta in catalog["languages"].values():
            all_voices.update(lmeta["voices"].keys())
        val = rest[0].strip().lower()
        if val not in all_voices:
            print(f"Invalid voice '{rest[0]}'. Supported: {', '.join(sorted(all_voices))}", file=sys.stderr)
            return 1
        data = _read_config_or_exit()
        data["faction"] = val
        _save_and_print(data)
        return 0

    if cmd == "volume":
        if len(rest) != 1:
            print("Expected one volume value (0.0 - 1.0).", file=sys.stderr)
            return 1
        try:
            v = float(rest[0])
            if not math.isfinite(v) or not (0.0 <= v <= 1.0):
                raise ValueError
        except ValueError:
            print(f"Invalid volume '{rest[0]}'. Must be a finite number between 0.0 and 1.0.", file=sys.stderr)
            return 1
        data = _read_config_or_exit()
        data["volume"] = round(v, 3)
        _save_and_print(data)
        return 0

    if cmd == "cooldown":
        if len(rest) != 1:
            print("Expected one cooldown value in seconds.", file=sys.stderr)
            return 1
        try:
            c = float(rest[0])
            if not math.isfinite(c) or not (0.0 <= c <= 3600.0):
                raise ValueError
        except ValueError:
            print(f"Invalid cooldown '{rest[0]}'. Must be between 0.0 and 3600.0.", file=sys.stderr)
            return 1
        data = _read_config_or_exit()
        data["cooldownSec"] = round(c, 3)
        _save_and_print(data)
        return 0

    if cmd == "custom-sound":
        if len(rest) != 1:
            print('Missing sound path (pass "" to clear).', file=sys.stderr)
            return 1
        p = rest[0].strip()
        if p and not Path(p).expanduser().is_file():
            print(f"Warning: file does not exist yet: {p}", file=sys.stderr)
        data = _read_config_or_exit()
        data["customSound"] = p
        _save_and_print(data)
        return 0

    if cmd == "include-ready":
        if len(rest) != 1:
            print("Expected on|off.", file=sys.stderr)
            return 1
        val = _parse_bool(rest[0])
        data = _read_config_or_exit()
        data["includeReady"] = val
        if val:
            _run_fetch(["all"], include_ready=True)
        _save_and_print(data)
        return 0

    if cmd == "auto-fetch":
        if len(rest) != 1:
            print("Expected on|off.", file=sys.stderr)
            return 1
        data = _read_config_or_exit()
        data["autoFetch"] = _parse_bool(rest[0])
        _save_and_print(data)
        return 0

    if cmd == "quiet-on-calls":
        if len(rest) != 1:
            print("Expected on|off.", file=sys.stderr)
            return 1
        data = _read_config_or_exit()
        data["quietOnCalls"] = _parse_bool(rest[0])
        _save_and_print(data)
        return 0

    if cmd == "subagents":
        if len(rest) != 1:
            print("Expected on|off.", file=sys.stderr)
            return 1
        data = _read_config_or_exit()
        data["notifySubagents"] = _parse_bool(rest[0])
        _save_and_print(data)
        return 0

    if cmd == "enable":
        data = _read_config_or_exit()
        data["enabled"] = True
        _save_and_print(data)
        return 0

    if cmd in ("disable", "mute"):
        data = _read_config_or_exit()
        data["enabled"] = False
        _save_and_print(data)
        return 0

    print(f"Unknown command: {cmd}\n", file=sys.stderr)
    print(USAGE, file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
