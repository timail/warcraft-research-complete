#!/usr/bin/env python3
"""Antigravity Stop hook: play Warcraft III completion lines across 10 languages + Babylon mode."""

from __future__ import annotations

import json
import os
import platform
import random
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

PLUGIN_NAME = "warcraft-research-complete"
SCRIPT_DIR = Path(__file__).resolve().parent
PLUGIN_ROOT = SCRIPT_DIR.parent
CATALOG_PATH = SCRIPT_DIR / "catalog.json"

BABYLON_ALIASES = {"babylon", "babel", "random", "вавилон"}

DEFAULT_CONFIG: dict[str, Any] = {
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

ALLOWED_TERMINATION_REASONS = {
    "",
    "NO_TOOL_CALL",
    "TERMINAL_STEP_TYPE",
    "INJECTED_RESPONSE",
}


def load_catalog() -> dict[str, Any]:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def normalize_lang(raw: str | None, catalog: dict[str, Any]) -> str:
    if not raw:
        return "en"
    code = raw.strip().lower().replace("_", "-")
    if code in BABYLON_ALIASES:
        return "babylon"
    langs = catalog.get("languages", {})
    if code in langs:
        return code
    aliases = catalog.get("aliases", {})
    if code in aliases and aliases[code] in langs:
        return aliases[code]
    prefix = code.split("-", 1)[0]
    if prefix in langs:
        return prefix
    if prefix in aliases and aliases[prefix] in langs:
        return aliases[prefix]
    return "en"


def xdg_config_path() -> Path:
    base = Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config"))
    return base / PLUGIN_NAME / "config.json"


def xdg_sounds_dir() -> Path:
    base = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))
    return base / PLUGIN_NAME / "sounds"


def tmp_state_path(suffix: str) -> Path:
    return Path(os.environ.get("TMPDIR") or "/tmp") / f"{PLUGIN_NAME}.{suffix}"


def load_config(catalog: dict[str, Any]) -> dict[str, Any]:
    cfg = dict(DEFAULT_CONFIG)
    candidates: list[Path] = []
    if env_cfg := os.environ.get("WARCRAFT_NOTIFY_CONFIG"):
        candidates.append(Path(env_cfg).expanduser())
    candidates.append(xdg_config_path())
    if plugin_data := os.environ.get("PLUGIN_DATA"):
        candidates.append(Path(plugin_data) / "config.json")

    for path in candidates:
        if path.is_file():
            try:
                loaded = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    cfg.update(loaded)
                    break
            except Exception:
                pass

    if env_lang := os.environ.get("WARCRAFT_NOTIFY_LANG"):
        cfg["language"] = env_lang
    if env_faction := os.environ.get("WARCRAFT_NOTIFY_FACTION"):
        cfg["faction"] = env_faction
    if env_vol := os.environ.get("WARCRAFT_NOTIFY_VOLUME"):
        try:
            cfg["volume"] = float(env_vol)
        except ValueError:
            pass
    if env_sound := os.environ.get("WARCRAFT_NOTIFY_SOUND"):
        cfg["customSound"] = env_sound

    cfg["language"] = normalize_lang(str(cfg.get("language") or "en"), catalog)
    return cfg


def sound_search_dirs() -> list[Path]:
    dirs = [xdg_sounds_dir()]
    if plugin_data := os.environ.get("PLUGIN_DATA"):
        dirs.append(Path(plugin_data) / "sounds")
    dirs.append(PLUGIN_ROOT / "sounds")
    return dirs


def find_in_dirs(lang: str, filename: str, dirs: list[Path]) -> Path | None:
    for d in dirs:
        candidate = d / lang / filename
        if candidate.is_file():
            return candidate
    # v1.0.0 backward-compatible flat layout for Russian sounds
    if lang == "ru":
        for d in dirs:
            candidate = d / filename
            if candidate.is_file():
                return candidate
    return None


def pick_voice_in_lang(
    lcode: str,
    lmeta: dict[str, Any],
    faction: str,
    dirs: list[Path],
) -> tuple[Path, str, str] | None:
    voices = lmeta.get("voices", {})

    if faction == "random":
        available = [
            (p, vkey, vmeta.get("quote", ""))
            for vkey, vmeta in voices.items()
            if (p := find_in_dirs(lcode, vmeta["file"], dirs)) is not None
        ]
        return random.choice(available) if available else None

    if faction in voices:
        vmeta = voices[faction]
        if p := find_in_dirs(lcode, vmeta["file"], dirs):
            return p, faction, vmeta.get("quote", "")

    default_faction = lmeta.get("defaultFaction")
    if default_faction and default_faction in voices:
        vmeta = voices[default_faction]
        if p := find_in_dirs(lcode, vmeta["file"], dirs):
            return p, default_faction, vmeta.get("quote", "")

    for vkey, vmeta in voices.items():
        if p := find_in_dirs(lcode, vmeta["file"], dirs):
            return p, vkey, vmeta.get("quote", "")

    return None


def read_last_babylon_lang() -> str:
    try:
        return tmp_state_path("last_lang").read_text(encoding="utf-8").strip()
    except Exception:
        return ""


def write_last_babylon_lang(lcode: str) -> None:
    try:
        tmp_state_path("last_lang").write_text(lcode, encoding="utf-8")
    except Exception:
        pass


def find_sound_file(
    cfg: dict[str, Any],
    catalog: dict[str, Any],
    lang_override: str | None = None,
    faction_override: str | None = None,
) -> tuple[Path | None, str, str, str]:
    """Returns (path, lang_code, voice_key, quote)."""
    custom = str(cfg.get("customSound") or "").strip()
    if custom and lang_override is None and faction_override is None:
        p = Path(custom).expanduser()
        if p.is_file():
            return p, "custom", "custom", ""

    languages = catalog.get("languages", {})
    dirs = sound_search_dirs()
    lang = (
        normalize_lang(lang_override, catalog)
        if lang_override is not None
        else str(cfg.get("language") or "en")
    )
    faction = (faction_override or str(cfg.get("faction") or "human")).strip().lower()

    if lang == "babylon":
        raw_pool = cfg.get("babylonLanguages") or []
        pool_set = {
            normalize_lang(str(x), catalog)
            for x in raw_pool
            if str(x).strip()
        }
        pool_set.discard("babylon")

        # Uniformly sample by LANGUAGE first (so 8-voice languages don't drown out 1-voice ones)
        available_langs: list[str] = []
        for lcode, lmeta in languages.items():
            if pool_set and lcode not in pool_set:
                continue
            if pick_voice_in_lang(lcode, lmeta, "random", dirs) is not None:
                available_langs.append(lcode)

        if not available_langs:
            return None, "babylon", "", ""

        candidates = available_langs
        if cfg.get("babylonNoRepeat", True) and len(available_langs) > 1:
            last_lang = read_last_babylon_lang()
            filtered = [c for c in available_langs if c != last_lang]
            if filtered:
                candidates = filtered

        chosen_lang = random.choice(candidates)
        pick = pick_voice_in_lang(chosen_lang, languages[chosen_lang], faction, dirs)
        if pick is None:
            pick = pick_voice_in_lang(chosen_lang, languages[chosen_lang], "random", dirs)
        if pick is None:
            return None, chosen_lang, "", ""

        write_last_babylon_lang(chosen_lang)
        path, vkey, quote = pick
        return path, chosen_lang, vkey, quote

    lmeta = languages.get(lang) or languages.get("en", {})
    pick = pick_voice_in_lang(lang, lmeta, faction, dirs)
    if pick is None:
        return None, lang, "", ""
    path, vkey, quote = pick
    return path, lang, vkey, quote


def trigger_background_fetch(lang: str) -> None:
    fetch_script = SCRIPT_DIR / "fetch-sounds.sh"
    if not fetch_script.is_file():
        return
    target = "all" if lang == "babylon" else lang
    stamp = tmp_state_path(f"fetching.{target}")
    now = time.time()
    try:
        if stamp.is_file() and (now - stamp.stat().st_mtime) < 60:
            return
        stamp.write_text(str(now), encoding="utf-8")
    except Exception:
        return
    try:
        subprocess.Popen(
            ["/bin/sh", str(fetch_script), target],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except Exception:
        pass


def check_and_update_cooldown(cooldown_sec: float) -> bool:
    if cooldown_sec <= 0:
        return True
    stamp = tmp_state_path("last")
    now = time.time()
    try:
        if stamp.is_file():
            last = float(stamp.read_text(encoding="utf-8").strip())
            if (now - last) < cooldown_sec:
                return False
        stamp.write_text(f"{now:.3f}", encoding="utf-8")
    except Exception:
        return True
    return True


def is_t3_internal_text_gen(payload: dict[str, Any]) -> bool:
    cwd = str(payload.get("cwd") or "")
    if "t3-antigravity-text-" in cwd:
        return True
    for ws in payload.get("workspacePaths") or []:
        if "t3-antigravity-text-" in str(ws):
            return True
    return False


def should_play(payload: dict[str, Any], cfg: dict[str, Any]) -> bool:
    if not cfg.get("enabled", True):
        return False

    if is_t3_internal_text_gen(payload):
        return False

    if not cfg.get("notifySubagents", False):
        conv_id = str(payload.get("conversationId") or "")
        root_id = str(payload.get("rootConversationId") or "")
        if conv_id and root_id and conv_id != root_id:
            return False

    reason = str(payload.get("terminationReason") or "")
    if reason not in ALLOWED_TERMINATION_REASONS:
        return False

    if cfg.get("onlyWhenFullyIdle", True) and payload.get("fullyIdle") is False:
        return False

    try:
        cooldown = float(cfg.get("cooldownSec", 2.0))
    except (TypeError, ValueError):
        cooldown = 2.0

    return check_and_update_cooldown(cooldown)


def play_detached(sound_path: Path, volume: float) -> bool:
    vol = max(0.0, min(1.0, volume))
    system = platform.system()
    cmd: list[str] | None = None

    if system == "Darwin":
        if afplay := shutil.which("afplay"):
            cmd = [afplay, "-v", f"{vol:.2f}", str(sound_path)]
    elif system == "Linux":
        if shutil.which("pw-play"):
            cmd = ["pw-play", "--volume", f"{vol:.2f}", str(sound_path)]
        elif shutil.which("paplay") and sound_path.suffix.lower() == ".wav":
            pa_vol = str(int(vol * 65536))
            cmd = ["paplay", f"--volume={pa_vol}", str(sound_path)]
        elif shutil.which("ffplay"):
            ff_vol = str(int(vol * 100))
            cmd = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", "-volume", ff_vol, str(sound_path)]
        elif shutil.which("mpg123") and sound_path.suffix.lower() == ".mp3":
            cmd = ["mpg123", "-q", str(sound_path)]
        elif shutil.which("aplay") and sound_path.suffix.lower() == ".wav":
            cmd = ["aplay", "-q", str(sound_path)]
    elif system == "Windows":
        ps = shutil.which("powershell") or shutil.which("pwsh")
        if ps:
            escaped = str(sound_path).replace("'", "''")
            if sound_path.suffix.lower() == ".wav":
                script = f"(New-Object Media.SoundPlayer '{escaped}').PlaySync()"
            else:
                script = (
                    "Add-Type -AssemblyName presentationCore; "
                    "$p = New-Object System.Windows.Media.MediaPlayer; "
                    f"$p.Open([uri]'{escaped}'); $p.Volume = {vol:.2f}; $p.Play(); "
                    "Start-Sleep -Seconds 3"
                )
            cmd = [ps, "-NoProfile", "-WindowStyle", "Hidden", "-Command", script]

    if not cmd:
        return False

    subprocess.Popen(
        cmd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    return True


def run_cli_list(catalog: dict[str, Any]) -> int:
    dirs = sound_search_dirs()
    total_clips = 0
    downloaded_clips = 0
    for lcode, lmeta in catalog.get("languages", {}).items():
        print(f"\n[{lcode}] {lmeta['name']} ({lmeta['nativeName']}) — default: {lmeta['defaultFaction']}")
        for vkey, vmeta in lmeta.get("voices", {}).items():
            total_clips += 1
            downloaded = find_in_dirs(lcode, vmeta["file"], dirs) is not None
            if downloaded:
                downloaded_clips += 1
            mark = "ok" if downloaded else "--"
            print(f"  [{mark}] {vkey:9} | {vmeta['label']:24} | \"{vmeta['quote']}\"")
    print(f"\nTotal: {downloaded_clips}/{total_clips} clips downloaded across {len(catalog.get('languages', {}))} languages.")
    print("Special mode: 'babylon' (or 'вавилон') — picks a different random language on every completion!")
    return 0


def run_cli_test(args: list[str], catalog: dict[str, Any]) -> int:
    cfg = load_config(catalog)
    languages = catalog.get("languages", {})
    aliases = catalog.get("aliases", {})

    lang_override: str | None = None
    faction_override: str | None = None

    if len(args) == 1:
        arg0 = args[0].strip().lower().replace("_", "-")
        if arg0 in languages or arg0 in aliases or arg0 in BABYLON_ALIASES:
            lang_override = arg0
        else:
            faction_override = arg0
    elif len(args) >= 2:
        lang_override = args[0]
        faction_override = args[1]

    sound_path, resolved_lang, vkey, quote = find_sound_file(
        cfg, catalog, lang_override=lang_override, faction_override=faction_override
    )
    if not sound_path:
        fetch_arg = "--all" if resolved_lang == "babylon" else resolved_lang
        print(
            f"Sound not downloaded for '{resolved_lang}'. "
            f"Run: ./scripts/fetch-sounds.sh {fetch_arg}",
            file=sys.stderr,
        )
        return 1

    try:
        vol = float(cfg.get("volume", 0.75))
    except (TypeError, ValueError):
        vol = 0.75

    if not play_detached(sound_path, vol):
        print("No supported audio player found on this system.", file=sys.stderr)
        return 1

    quote_part = f' — "{quote}"' if quote else ""
    print(f"Playing [{resolved_lang}/{vkey}] {sound_path.name}{quote_part} (volume={vol:.2f})")
    return 0


def main() -> int:
    if len(sys.argv) >= 2:
        if sys.argv[1] == "--list":
            return run_cli_list(load_catalog())
        if sys.argv[1] == "--test":
            return run_cli_test(sys.argv[2:], load_catalog())

    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        if not isinstance(payload, dict):
            payload = {}

        catalog = load_catalog()
        cfg = load_config(catalog)
        if should_play(payload, cfg):
            sound_path, resolved_lang, _, _ = find_sound_file(cfg, catalog)
            if sound_path:
                try:
                    vol = float(cfg.get("volume", 0.75))
                except (TypeError, ValueError):
                    vol = 0.75
                play_detached(sound_path, vol)
            else:
                trigger_background_fetch(resolved_lang)
    except Exception:
        # Never block or break the agent loop on notification errors
        pass
    finally:
        sys.stdout.write('{"decision": "allow"}\n')
        sys.stdout.flush()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
