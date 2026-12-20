#!/usr/bin/env python3
"""Antigravity Stop hook: Babylon Mode Warcraft III completion voice lines."""

from __future__ import annotations

import contextlib
import json
import math
import os
import platform
import random
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Iterator

PLUGIN_NAME = "warcraft-research-complete"
SCRIPT_DIR = Path(__file__).resolve().parent
PLUGIN_ROOT = SCRIPT_DIR.parent
CATALOG_PATH = SCRIPT_DIR / "catalog.json"

BABYLON_ALIASES = {"babylon", "babel", "random", "вавилон"}

DEFAULT_CONFIG: dict[str, Any] = {
    "enabled": True,
    "language": "babylon",
    "faction": "random",
    "babylonLanguages": [],
    "babylonNoRepeat": True,
    "includeReady": False,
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


def debug_log(msg: str) -> None:
    if os.environ.get("WARCRAFT_NOTIFY_DEBUG"):
        sys.stderr.write(f"[wrc] {msg}\n")


def load_catalog() -> dict[str, Any]:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def normalize_lang(raw: str | None, catalog: dict[str, Any], *, strict: bool = False) -> str | None:
    if not raw:
        return None if strict else "babylon"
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
    return None if strict else "babylon"


def xdg_config_path() -> Path:
    if env_cfg := os.environ.get("WARCRAFT_NOTIFY_CONFIG"):
        return Path(env_cfg).expanduser()
    base = Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config"))
    return base / PLUGIN_NAME / "config.json"


def xdg_sounds_dir() -> Path:
    base = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))
    return base / PLUGIN_NAME / "sounds"


def state_dir() -> Path:
    if env_dir := os.environ.get("WARCRAFT_NOTIFY_STATE_DIR"):
        d = Path(env_dir).expanduser()
    elif platform.system() == "Windows":
        base = Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir())
        d = base / PLUGIN_NAME / "state"
    else:
        base = Path(os.environ.get("XDG_STATE_HOME") or (Path.home() / ".local" / "state"))
        d = base / PLUGIN_NAME
    d.mkdir(parents=True, exist_ok=True)
    if platform.system() != "Windows":
        try:
            os.chmod(d, 0o700)
        except OSError:
            pass
    return d


@contextlib.contextmanager
def state_lock() -> Iterator[Path]:
    """Acquire an exclusive lock on a persistent state.lock file (never the replaced JSON)."""
    sdir = state_dir()
    lock_path = sdir / "state.lock"
    with lock_path.open("a+b") as lf:
        if platform.system() == "Windows":
            import msvcrt

            lf.seek(0)
            if lock_path.stat().st_size == 0:
                lf.write(b"0")
                lf.flush()
            lf.seek(0)
            msvcrt.locking(lf.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield sdir
            finally:
                lf.seek(0)
                msvcrt.locking(lf.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
            try:
                yield sdir
            finally:
                fcntl.flock(lf.fileno(), fcntl.LOCK_UN)


def read_state(sdir: Path) -> dict[str, Any]:
    path = sdir / "state.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def write_state(sdir: Path, data: dict[str, Any]) -> None:
    target = sdir / "state.json"
    fd, tmp_name = tempfile.mkstemp(prefix=".state.", suffix=".tmp", dir=str(sdir))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, allow_nan=False)
        os.replace(tmp_name, target)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass


def safe_float(val: Any, default: float, lo: float, hi: float) -> float:
    try:
        f = float(val)
        if not math.isfinite(f):
            return default
        return max(lo, min(hi, f))
    except (TypeError, ValueError):
        return default


def load_config(catalog: dict[str, Any]) -> dict[str, Any]:
    cfg = dict(DEFAULT_CONFIG)
    candidates: list[Path] = [xdg_config_path()]
    default_cfg = Path.home() / ".config" / PLUGIN_NAME / "config.json"
    if default_cfg not in candidates:
        candidates.append(default_cfg)
    if plugin_data := os.environ.get("PLUGIN_DATA"):
        candidates.append(Path(plugin_data) / "config.json")

    for path in candidates:
        if path.is_file():
            try:
                loaded = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    cfg.update(loaded)
                    break
            except Exception as exc:
                debug_log(f"Ignoring invalid config at {path}: {exc}")

    if env_lang := os.environ.get("WARCRAFT_NOTIFY_LANG"):
        cfg["language"] = env_lang
    if env_faction := os.environ.get("WARCRAFT_NOTIFY_FACTION"):
        cfg["faction"] = env_faction
    if env_vol := os.environ.get("WARCRAFT_NOTIFY_VOLUME"):
        cfg["volume"] = env_vol
    if env_sound := os.environ.get("WARCRAFT_NOTIFY_SOUND"):
        cfg["customSound"] = env_sound

    cfg["language"] = normalize_lang(str(cfg.get("language") or "babylon"), catalog)
    cfg["volume"] = safe_float(cfg.get("volume"), 0.75, 0.0, 1.0)
    cfg["cooldownSec"] = safe_float(cfg.get("cooldownSec"), 2.0, 0.0, 3600.0)
    return cfg


def sound_search_dirs() -> list[Path]:
    dirs = [xdg_sounds_dir()]
    default_dir = Path.home() / ".local" / "share" / PLUGIN_NAME / "sounds"
    if default_dir not in dirs:
        dirs.append(default_dir)
    if plugin_data := os.environ.get("PLUGIN_DATA"):
        dirs.append(Path(plugin_data) / "sounds")
    dirs.append(PLUGIN_ROOT / "sounds")
    return dirs


def find_in_dirs(lang: str, filename: str, dirs: list[Path]) -> Path | None:
    for d in dirs:
        candidate = d / lang / filename
        if candidate.is_file():
            return candidate
    if lang == "ru":
        for d in dirs:
            candidate = d / filename
            if candidate.is_file():
                return candidate
    return None


def eligible_voices(lmeta: dict[str, Any], *, allow_ready: bool) -> dict[str, dict[str, Any]]:
    voices = lmeta.get("voices", {})
    if allow_ready:
        return voices
    return {k: v for k, v in voices.items() if v.get("event", "complete") == "complete"}


def pick_voice_in_lang(
    lcode: str,
    lmeta: dict[str, Any],
    faction: str,
    dirs: list[Path],
    *,
    allow_ready: bool,
) -> tuple[Path, str, str, str] | None:
    voices = eligible_voices(lmeta, allow_ready=allow_ready)
    if not voices:
        return None

    if faction == "random":
        available = [
            (p, vkey, vmeta.get("quote", ""), vmeta.get("translation", ""))
            for vkey, vmeta in voices.items()
            if (p := find_in_dirs(lcode, vmeta["file"], dirs)) is not None
        ]
        return random.choice(available) if available else None

    if faction in voices:
        vmeta = voices[faction]
        if p := find_in_dirs(lcode, vmeta["file"], dirs):
            return p, faction, vmeta.get("quote", ""), vmeta.get("translation", "")

    default_faction = lmeta.get("defaultFaction")
    if default_faction and default_faction in voices:
        vmeta = voices[default_faction]
        if p := find_in_dirs(lcode, vmeta["file"], dirs):
            return p, default_faction, vmeta.get("quote", ""), vmeta.get("translation", "")

    for vkey, vmeta in voices.items():
        if p := find_in_dirs(lcode, vmeta["file"], dirs):
            return p, vkey, vmeta.get("quote", ""), vmeta.get("translation", "")

    return None


def find_sound_file(
    cfg: dict[str, Any],
    catalog: dict[str, Any],
    *,
    lang_override: str | None = None,
    faction_override: str | None = None,
    last_lang: str = "",
) -> tuple[Path | None, str, str, str, str]:
    """Returns (path, lang_code, voice_key, quote, translation)."""
    custom = str(cfg.get("customSound") or "").strip()
    if custom and lang_override is None and faction_override is None:
        p = Path(custom).expanduser()
        if p.is_file():
            return p, "custom", "custom", "", ""

    languages = catalog.get("languages", {})
    dirs = sound_search_dirs()
    lang = (
        normalize_lang(lang_override, catalog)
        if lang_override is not None
        else str(cfg.get("language") or "babylon")
    )
    faction = (faction_override or str(cfg.get("faction") or "random")).strip().lower()
    include_ready = bool(cfg.get("includeReady", False))

    if lang == "babylon":
        raw_pool = cfg.get("babylonLanguages") or []
        pool_set: set[str] = set()
        for entry in raw_pool:
            resolved = normalize_lang(str(entry), catalog, strict=True)
            if resolved and resolved != "babylon":
                pool_set.add(resolved)

        # If user explicitly picked a ready-only language in babylonLanguages, allow its clips
        available_langs: list[str] = []
        for lcode, lmeta in languages.items():
            if pool_set and lcode not in pool_set:
                continue
            allow_r = include_ready or (lcode in pool_set and not eligible_voices(lmeta, allow_ready=False))
            if pick_voice_in_lang(lcode, lmeta, "random", dirs, allow_ready=allow_r) is not None:
                available_langs.append(lcode)

        if not available_langs:
            return None, "babylon", "", "", ""

        candidates = available_langs
        if cfg.get("babylonNoRepeat", True) and len(available_langs) > 1 and last_lang:
            filtered = [c for c in available_langs if c != last_lang]
            if filtered:
                candidates = filtered

        chosen_lang = random.choice(candidates)
        chosen_meta = languages[chosen_lang]
        allow_r = include_ready or (chosen_lang in pool_set and not eligible_voices(chosen_meta, allow_ready=False))
        pick = pick_voice_in_lang(chosen_lang, chosen_meta, faction, dirs, allow_ready=allow_r)
        if pick is None:
            pick = pick_voice_in_lang(chosen_lang, chosen_meta, "random", dirs, allow_ready=allow_r)
        if pick is None:
            return None, chosen_lang, "", "", ""
        path, vkey, quote, translation = pick
        return path, chosen_lang, vkey, quote, translation

    if lang not in languages:
        lang = "en"
    lmeta = languages[lang]
    # If a user explicitly selected a language whose clips are 'ready' (e.g. ko/es/pl), allow them
    allow_r = include_ready or not eligible_voices(lmeta, allow_ready=False)
    pick = pick_voice_in_lang(lang, lmeta, faction, dirs, allow_ready=allow_r)
    if pick is None:
        return None, lang, "", "", ""
    path, vkey, quote, translation = pick
    return path, lang, vkey, quote, translation


def trigger_background_fetch(lang: str) -> None:
    fetch_py = SCRIPT_DIR / "fetch.py"
    if not fetch_py.is_file():
        return
    target = "babylon" if lang == "babylon" else lang
    try:
        sdir = state_dir()
        stamp = sdir / f"fetching.{target}"
        now = time.time()
        if stamp.is_file() and (now - stamp.stat().st_mtime) < 60:
            return
        stamp.write_text(str(now), encoding="utf-8")
        kwargs: dict[str, Any] = {
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
        }
        if platform.system() == "Windows":
            kwargs["creationflags"] = (
                subprocess.CREATE_NO_WINDOW
                | subprocess.DETACHED_PROCESS
                | subprocess.CREATE_NEW_PROCESS_GROUP
            )
        else:
            kwargs["start_new_session"] = True
        subprocess.Popen([sys.executable, str(fetch_py), "--quiet", target], **kwargs)
    except Exception as exc:
        debug_log(f"Background fetch failed: {exc}")


def is_t3_internal_text_gen(payload: dict[str, Any]) -> bool:
    cwd = str(payload.get("cwd") or "")
    if "t3-antigravity-text-" in cwd:
        return True
    for ws in payload.get("workspacePaths") or []:
        if "t3-antigravity-text-" in str(ws):
            return True
    return False


def should_consider_playing(payload: dict[str, Any], cfg: dict[str, Any]) -> bool:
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

    return True


def sanitized_linux_env() -> dict[str, str]:
    """Ensure C locale (fixes pw-play decimal comma bug) and strip T3 AppImage LD_LIBRARY_PATH."""
    env = dict(os.environ)
    env["LC_ALL"] = "C"
    ld = env.get("LD_LIBRARY_PATH")
    if ld:
        cleaned = [
            p
            for p in ld.split(":")
            if p and "/.mount_" not in p and "t3code" not in p.lower() and "/appimage" not in p.lower()
        ]
        if cleaned:
            env["LD_LIBRARY_PATH"] = ":".join(cleaned)
        else:
            env.pop("LD_LIBRARY_PATH", None)
    return env


def play_detached(sound_path: Path, volume: float) -> bool:
    vol = max(0.0, min(1.0, volume))
    system = platform.system()
    ext = sound_path.suffix.lower()
    cmd: list[str] | None = None
    env: dict[str, str] | None = None

    if system == "Darwin":
        afplay = "/usr/bin/afplay" if os.access("/usr/bin/afplay", os.X_OK) else shutil.which("afplay")
        if afplay:
            cmd = [afplay, "-v", f"{vol:.2f}", str(sound_path)]
    elif system == "Linux":
        env = sanitized_linux_env()
        if ext == ".mp3":
            if shutil.which("ffplay"):
                cmd = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", "-volume", str(int(vol * 100)), str(sound_path)]
            elif shutil.which("mpv"):
                cmd = ["mpv", "--no-video", "--really-quiet", f"--volume={int(vol * 100)}", str(sound_path)]
            elif shutil.which("mpg123"):
                cmd = ["mpg123", "-q", "-f", str(int(vol * 32768)), str(sound_path)]
            elif shutil.which("pw-play"):
                cmd = ["pw-play", "--volume", f"{vol:.2f}", str(sound_path)]
        else:
            if shutil.which("pw-play"):
                cmd = ["pw-play", "--volume", f"{vol:.2f}", str(sound_path)]
            elif shutil.which("paplay"):
                cmd = ["paplay", f"--volume={int(vol * 65536)}", str(sound_path)]
            elif shutil.which("ffplay"):
                cmd = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", "-volume", str(int(vol * 100)), str(sound_path)]
            elif shutil.which("mpv"):
                cmd = ["mpv", "--no-video", "--really-quiet", f"--volume={int(vol * 100)}", str(sound_path)]
            elif shutil.which("aplay"):
                cmd = ["aplay", "-q", str(sound_path)]

        # WSL bridge fallback if no native Linux audio player is installed
        if not cmd and os.environ.get("WSL_DISTRO_NAME") and shutil.which("powershell.exe") and shutil.which("wslpath"):
            win_path = subprocess.check_output(["wslpath", "-w", str(sound_path)], text=True).strip()
            escaped = win_path.replace("'", "''")
            cmd = [
                "powershell.exe",
                "-NoProfile",
                "-WindowStyle",
                "Hidden",
                "-Command",
                f"(New-Object Media.SoundPlayer '{escaped}').PlaySync()",
            ]
            env = None
    elif system == "Windows":
        ps = shutil.which("powershell") or shutil.which("pwsh")
        if ps:
            uri = sound_path.resolve().as_uri().replace("'", "''")
            script = (
                "Add-Type -AssemblyName presentationCore; "
                "$p = New-Object System.Windows.Media.MediaPlayer; "
                f"$p.Open([uri]'{uri}'); $p.Volume = {vol:.2f}; $p.Play(); "
                "Start-Sleep -Seconds 3; $p.Close()"
            )
            cmd = [ps, "-STA", "-NoProfile", "-WindowStyle", "Hidden", "-Command", script]

    if not cmd:
        return False

    kwargs: dict[str, Any] = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "env": env,
    }
    if system == "Windows":
        kwargs["creationflags"] = (
            subprocess.CREATE_NO_WINDOW
            | subprocess.DETACHED_PROCESS
            | subprocess.CREATE_NEW_PROCESS_GROUP
        )
    else:
        kwargs["start_new_session"] = True

    subprocess.Popen(cmd, **kwargs)
    return True


def run_cli_list(catalog: dict[str, Any]) -> int:
    dirs = sound_search_dirs()
    complete_langs = 0
    complete_clips = 0
    downloaded_complete = 0
    ready_clips = 0
    downloaded_ready = 0

    for lcode, lmeta in catalog.get("languages", {}).items():
        has_complete = any(v.get("event", "complete") == "complete" for v in lmeta["voices"].values())
        if has_complete:
            complete_langs += 1
        badge = "babylon" if has_complete else "bonus/ready"
        flag = lmeta.get("flag", "")
        print(f"\n{flag} [{lcode}] {lmeta['name']} ({lmeta['nativeName']}) [{badge}]")
        for vkey, vmeta in lmeta.get("voices", {}).items():
            downloaded = find_in_dirs(lcode, vmeta["file"], dirs) is not None
            ev = vmeta.get("event", "complete")
            if ev == "complete":
                complete_clips += 1
                if downloaded:
                    downloaded_complete += 1
            else:
                ready_clips += 1
                if downloaded:
                    downloaded_ready += 1
            mark = "ok" if downloaded else "--"
            ev_tag = vmeta.get("tier", ev)
            tr = vmeta.get("translation", "")
            tr_part = f" ({tr})" if tr and tr != vmeta["quote"] else ""
            print(f"  [{mark}] {vkey:9} | {ev_tag:8} | {vmeta['label']:22} | \"{vmeta['quote']}\"{tr_part}")

    print(
        f"\nBabylon completion pool: {downloaded_complete}/{complete_clips} clips across {complete_langs} languages."
    )
    print(f"Bonus ready/ack clips:   {downloaded_ready}/{ready_clips} clips (opt-in via include-ready or explicit lang).")
    return 0


def run_cli_test(args: list[str], catalog: dict[str, Any]) -> int:
    cfg = load_config(catalog)
    lang_override: str | None = None
    faction_override: str | None = None

    if len(args) == 1:
        resolved = normalize_lang(args[0], catalog, strict=True)
        if resolved is not None:
            lang_override = resolved
        else:
            faction_override = args[0].strip().lower()
    elif len(args) >= 2:
        resolved = normalize_lang(args[0], catalog, strict=True)
        if resolved is None:
            print(f"Unknown language: {args[0]}", file=sys.stderr)
            return 1
        lang_override = resolved
        faction_override = args[1].strip().lower()

    with state_lock() as sdir:
        st = read_state(sdir)
        last_lang = str(st.get("last_lang") or "")
        sound_path, resolved_lang, vkey, quote, translation = find_sound_file(
            cfg,
            catalog,
            lang_override=lang_override,
            faction_override=faction_override,
            last_lang=last_lang,
        )
        if not sound_path:
            fetch_arg = "babylon" if resolved_lang == "babylon" else resolved_lang
            print(
                f"Sound not downloaded for '{resolved_lang}'. Run: ./scripts/fetch-sounds.sh {fetch_arg}",
                file=sys.stderr,
            )
            return 1

        vol = safe_float(cfg.get("volume"), 0.75, 0.0, 1.0)
        if not play_detached(sound_path, vol):
            print("No supported audio player found on this system.", file=sys.stderr)
            return 1

        if (lang_override or cfg.get("language")) == "babylon" and resolved_lang not in ("", "custom"):
            st["last_lang"] = resolved_lang
            write_state(sdir, st)

    flag = catalog.get("languages", {}).get(resolved_lang, {}).get("flag", "")
    tr_part = f" ({translation})" if translation and translation != quote else ""
    quote_part = f' — "{quote}"{tr_part}' if quote else ""
    prefix = f"{flag} " if flag else ""
    print(f"Playing {prefix}[{resolved_lang}/{vkey}] {sound_path.name}{quote_part} (volume={vol:.2f})")
    return 0


def handle_hook() -> int:
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        if not isinstance(payload, dict):
            payload = {}

        catalog = load_catalog()
        cfg = load_config(catalog)
        if should_consider_playing(payload, cfg):
            with state_lock() as sdir:
                st = read_state(sdir)
                now = time.time()
                cooldown = float(cfg.get("cooldownSec", 2.0))
                last_played = safe_float(st.get("last_played"), 0.0, 0.0, 1e18)
                if cooldown > 0 and (now - last_played) < cooldown:
                    debug_log("Skipped due to cooldown")
                else:
                    last_lang = str(st.get("last_lang") or "")
                    sound_path, resolved_lang, _, _, _ = find_sound_file(
                        cfg, catalog, last_lang=last_lang
                    )
                    if sound_path:
                        vol = float(cfg.get("volume", 0.75))
                        if play_detached(sound_path, vol):
                            st["last_played"] = round(now, 3)
                            if cfg.get("language") == "babylon" and resolved_lang not in ("", "custom"):
                                st["last_lang"] = resolved_lang
                            write_state(sdir, st)
                    else:
                        trigger_background_fetch(resolved_lang)
    except Exception as exc:
        debug_log(f"Hook error (failing open): {exc}")
    finally:
        sys.stdout.write('{"decision": "allow"}\n')
        sys.stdout.flush()

    return 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args:
        if args[0] == "--list":
            return run_cli_list(load_catalog())
        if args[0] == "--test":
            return run_cli_test(args[1:], load_catalog())
        if args[0] in ("-h", "--help"):
            print("Usage: play-sound.py [--list | --test [lang] [faction]]")
            print("When invoked with Stop hook JSON on stdin, plays sound and outputs {\"decision\": \"allow\"}.")
            return 0

    if sys.stdin.isatty():
        print("Usage: play-sound.py [--list | --test [lang] [faction]]")
        print("Tip: Run `./scripts/configure.sh test` to hear Babylon Mode right now.")
        return 0

    return handle_hook()


if __name__ == "__main__":
    raise SystemExit(main())
