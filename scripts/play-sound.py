#!/usr/bin/env python3
"""Universal hook & sound trigger entrypoint for warcraft-research-complete.

Works both standalone inside an Antigravity plugin directory (`hooks.json`) and
as the shared hook target for Claude Code, Codex, OpenCode, and generic CLI calls.
"""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import wrc_adapters as adapters  # noqa: E402
import wrc_core as core  # noqa: E402

# Re-export v1.3 public symbols so existing callers and tests stay 100% compatible.
PLUGIN_NAME = core.PLUGIN_NAME
PLUGIN_ROOT = core.PLUGIN_ROOT
CATALOG_PATH = core.CATALOG_PATH
BABYLON_ALIASES = core.BABYLON_ALIASES
DEFAULT_CONFIG = core.DEFAULT_CONFIG
ALLOWED_TERMINATION_REASONS = adapters.ALLOWED_TERMINATION_REASONS

debug_log = core.debug_log
load_catalog = core.load_catalog
normalize_lang = core.normalize_lang
xdg_config_path = core.xdg_config_path
xdg_sounds_dir = core.xdg_sounds_dir
state_dir = core.state_dir
state_lock = core.state_lock
read_state = core.read_state
write_state = core.write_state
safe_float = core.safe_float
load_config = core.load_config
sound_search_dirs = core.sound_search_dirs
find_in_dirs = core.find_in_dirs
eligible_voices = core.eligible_voices
pick_voice_in_lang = core.pick_voice_in_lang
find_sound_file = core.find_sound_file
trigger_background_fetch = core.trigger_background_fetch
sanitized_linux_env = core.sanitized_linux_env
play_detached = core.play_detached
run_cli_list = core.run_cli_list
run_cli_test = core.run_cli_test
is_t3_internal_text_gen = adapters.is_t3_internal_text_gen
should_consider_playing = adapters.should_consider_playing
handle_hook = adapters.handle_hook


def _stdin_is_tty() -> bool:
    if sys.stdin is None:
        return False
    try:
        return bool(sys.stdin.isatty())
    except Exception:
        return False


def print_usage() -> None:
    print("Usage: play-sound.py [--play | --source <provider> | --list | --test [lang] [faction]]")
    print("Providers: antigravity | claude | codex | opencode | cursor | cli")
    print("Tip: Run `warcraft-sound test` to hear Babylon Mode right now.")


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)

    source: str | None = None
    is_subagent = False
    direct_play = False
    lang_override: str | None = None
    faction_override: str | None = None

    def fail_arg(msg: str) -> int:
        if _stdin_is_tty():
            print(f"Error: {msg}", file=sys.stderr)
            print_usage()
            return 2
        core.debug_log(f"Argument error (failing open): {msg}")
        return 0

    i = 0
    while i < len(args):
        tok = args[i]
        if tok == "--list":
            return core.run_cli_list(core.load_catalog())
        if tok == "--test":
            return core.run_cli_test(args[i + 1 :], core.load_catalog())
        if tok in ("-h", "--help"):
            print_usage()
            return 0
        if tok == "--play":
            direct_play = True
            i += 1
        elif tok == "--source":
            if i + 1 >= len(args) or not args[i + 1].strip():
                return fail_arg("Missing value for --source")
            source = args[i + 1]
            i += 2
        elif tok.startswith("--source="):
            val = tok.split("=", 1)[1]
            if not val.strip():
                return fail_arg("Missing value for --source")
            source = val
            i += 1
        elif tok == "--lang":
            if i + 1 >= len(args) or not args[i + 1].strip():
                return fail_arg("Missing value for --lang")
            lang_override = args[i + 1]
            i += 2
        elif tok.startswith("--lang="):
            val = tok.split("=", 1)[1]
            if not val.strip():
                return fail_arg("Missing value for --lang")
            lang_override = val
            i += 1
        elif tok == "--faction":
            if i + 1 >= len(args) or not args[i + 1].strip():
                return fail_arg("Missing value for --faction")
            faction_override = args[i + 1]
            i += 2
        elif tok.startswith("--faction="):
            val = tok.split("=", 1)[1]
            if not val.strip():
                return fail_arg("Missing value for --faction")
            faction_override = val
            i += 1
        elif tok == "--subagent":
            is_subagent = True
            i += 1
        elif tok == "--wrc-managed":
            i += 1
        else:
            return fail_arg(f"Unknown option: {tok}")

    resolved_source = adapters.resolve_explicit_source(source) if source is not None else None
    if direct_play:
        return adapters.handle_hook(
            resolved_source or "cli",
            is_subagent=is_subagent,
            read_stdin=False,
            lang_override=lang_override,
            faction_override=faction_override,
        )

    if resolved_source == "cli":
        return adapters.handle_hook(
            "cli",
            is_subagent=is_subagent,
            read_stdin=False,
            lang_override=lang_override,
            faction_override=faction_override,
        )

    if resolved_source == "opencode":
        return adapters.handle_hook(
            "opencode",
            is_subagent=is_subagent,
            read_stdin=not _stdin_is_tty(),
            lang_override=lang_override,
            faction_override=faction_override,
        )

    if source is None and _stdin_is_tty():
        print_usage()
        return 0

    return adapters.handle_hook(
        resolved_source,
        is_subagent=is_subagent,
        read_stdin=True,
        lang_override=lang_override,
        faction_override=faction_override,
    )


if __name__ == "__main__":
    raise SystemExit(main())
