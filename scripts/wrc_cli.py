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
  test [lang] [faction]        Play a sound now (ignores cooldown; try: test babylon)
  play [--source <name>]       Universal trigger (respects enabled & cooldown; for Pi, Cursor, scripts)
  list                         List all languages, voices, quotes, and download status

Multi-provider setup & management:
  install [options]            Install core app, download clips & wire T3/OpenCode/Claude/Codex/Antigravity
  sync [--dry-run] [--quiet]   Auto-wire newly installed providers & T3 profiles (no git re-clone needed)
  doctor [--fix]               Diagnose Python, audio, clips, hooks, Codex config.toml & T3 coverage
  uninstall [--restore-t3]     Surgically remove managed hooks, plugin files, core app & shim

Lowkey tuning:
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

    catalog = core.load_catalog()
    cfg_path = core.xdg_config_path()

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
