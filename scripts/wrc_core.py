#!/usr/bin/env python3
"""Provider-agnostic core engine for warcraft-research-complete (Babylon Mode)."""

from __future__ import annotations

import contextlib
import json
import math
import os
import platform
import random
import shutil
import stat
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
    "autoFetch": True,
    "quietOnCalls": True,
    "volume": 0.75,
    "cooldownSec": 2.0,
    "notifySubagents": False,
    "onlyWhenFullyIdle": True,
    "customSound": "",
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
    base = Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config")).expanduser()
    return base / PLUGIN_NAME / "config.json"


def xdg_data_dir() -> Path:
    base = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share")).expanduser()
    return base / PLUGIN_NAME


def xdg_app_dir() -> Path:
    if env_app := os.environ.get("WARCRAFT_NOTIFY_APP_DIR"):
        return Path(env_app).expanduser()
    return xdg_data_dir() / "app"


def xdg_sounds_dir() -> Path:
    return xdg_data_dir() / "sounds"


def state_dir() -> Path:
    if env_dir := os.environ.get("WARCRAFT_NOTIFY_STATE_DIR"):
        d = Path(env_dir).expanduser()
    elif platform.system() == "Windows":
        base = Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()).expanduser()
        d = base / PLUGIN_NAME / "state"
    else:
        base = Path(os.environ.get("XDG_STATE_HOME") or (Path.home() / ".local" / "state")).expanduser()
        d = base / PLUGIN_NAME
    d.mkdir(parents=True, exist_ok=True)
    if platform.system() != "Windows":
        try:
            os.chmod(d, 0o700)
        except OSError:
            pass
    return d


def _is_shim_or_venv(path_str: str) -> bool:
    p = Path(path_str)
    parts_low = [part.lower() for part in p.parts]
    if "shims" in parts_low:
        return True
    parent = p.parent
    grand = parent.parent
    if (grand / "pyvenv.cfg").is_file() or (grand / "conda-meta").is_dir():
        return True
    return False


def _is_unsafe_path_dir(dir_path: str) -> bool:
    """Reject world-writable or untrusted foreign/group-writable directories in PATH (POSIX)."""
    if platform.system() == "Windows" or not hasattr(os, "getuid"):
        return False
    try:
        st = os.stat(dir_path)
    except OSError:
        return True
    mode = stat.S_IMODE(st.st_mode)
    if mode & stat.S_IWOTH:
        return True
    uid = os.getuid()
    if st.st_uid not in (0, uid):
        return True
    if (mode & stat.S_IWGRP) and st.st_uid != uid:
        # Allow root:root 0775 (containers/system) and macOS root:admin (gid 80) Framework/Homebrew dirs
        if st.st_uid == 0 and st.st_gid == 0:
            return False
        if platform.system() == "Darwin" and st.st_uid == 0 and st.st_gid == 80:
            return False
        real = os.path.realpath(dir_path)
        if real not in ("/opt/homebrew/bin", "/usr/local/bin"):
            return True
    return False


def _is_unsafe_binary(candidate: str) -> bool:
    if platform.system() == "Windows" or not hasattr(os, "getuid"):
        return False
    lex_parent = os.path.dirname(os.path.abspath(candidate))
    if _is_unsafe_path_dir(lex_parent):
        return True
    real_cand = os.path.realpath(candidate)
    real_parent = os.path.dirname(real_cand)
    if real_parent != lex_parent and _is_unsafe_path_dir(real_parent):
        return True
    try:
        st = os.stat(real_cand)
    except OSError:
        return True
    mode = stat.S_IMODE(st.st_mode)
    if mode & stat.S_IWOTH:
        return True
    uid = os.getuid()
    if st.st_uid not in (0, uid):
        return True
    return False


def is_usable_python3(candidate: str) -> bool:
    if not candidate or not os.path.isfile(candidate) or not os.access(candidate, os.X_OK):
        return False
    if _is_unsafe_binary(candidate):
        return False
    # On macOS, /usr/bin/python3 is an xcrun stub that pops a modal GUI dialog if CLT is missing.
    if platform.system() == "Darwin" and (
        os.path.abspath(candidate) == "/usr/bin/python3"
        or os.path.realpath(candidate) == "/usr/bin/python3"
    ):
        try:
            res = subprocess.run(
                ["/usr/bin/xcode-select", "-p"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=2,
            )
            if res.returncode != 0:
                return False
        except Exception:
            return False
    try:
        res = subprocess.run(
            [candidate, "-c", "import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3,
        )
        return res.returncode == 0
    except Exception:
        return False


def resolve_python3() -> str:
    """Return a lexical, stable python3 >= 3.9 path safe for GUI apps (deprioritizing shims/venvs)."""
    venv_bins: set[str] = set()
    for env_key in ("VIRTUAL_ENV", "CONDA_PREFIX"):
        if v := os.environ.get(env_key):
            venv_bins.add(os.path.abspath(os.path.join(v, "bin")))
            venv_bins.add(os.path.abspath(os.path.join(v, "Scripts")))

    primary: list[str] = []
    fallback: list[str] = []

    def add_candidate(raw: str, *, deprioritize: bool = False) -> None:
        if not raw or not os.path.isabs(raw):
            return
        lex = os.path.abspath(raw)
        if deprioritize or _is_shim_or_venv(lex):
            fallback.append(lex)
        else:
            primary.append(lex)

    # 1. Preferred standard locations first (Homebrew / /usr/local)
    for fixed in ("/opt/homebrew/bin/python3", "/usr/local/bin/python3"):
        add_candidate(fixed)

    # 2. Walk every absolute directory in PATH (skipping relative, world-writable, and active venv dirs)
    for raw_dir in os.environ.get("PATH", "").split(os.pathsep):
        if not raw_dir or not os.path.isabs(raw_dir):
            continue
        abs_dir = os.path.abspath(raw_dir)
        if _is_unsafe_path_dir(abs_dir):
            continue
        cand = os.path.join(abs_dir, "python3")
        add_candidate(cand, deprioritize=(abs_dir in venv_bins))

    # 3. System python3 and base_prefix before current sys.executable (in case running inside a venv)
    add_candidate("/usr/bin/python3")
    if sys.base_prefix:
        add_candidate(os.path.join(sys.base_prefix, "bin", "python3"))
    add_candidate(sys.executable, deprioritize=(sys.prefix != sys.base_prefix))

    seen: set[str] = set()
    for cand in primary + fallback:
        if cand in seen:
            continue
        seen.add(cand)
        if is_usable_python3(cand):
            return cand

    return os.path.abspath(sys.executable)


@contextlib.contextmanager
def state_lock(timeout_sec: float = 1.0) -> Iterator[Path]:
    """Acquire an exclusive lock on persistent state.lock with a bounded timeout."""
    sdir = state_dir()
    lock_path = sdir / "state.lock"
    deadline = time.monotonic() + max(0.05, timeout_sec)
    with lock_path.open("a+b") as lf:
        if platform.system() == "Windows":
            import msvcrt

            lf.seek(0, os.SEEK_END)
            if lf.tell() == 0:
                lf.write(b"0")
                lf.flush()
            while True:
                lf.seek(0)
                try:
                    msvcrt.locking(lf.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    if time.monotonic() >= deadline:
                        raise TimeoutError("Timed out waiting for warcraft-sound state.lock")
                    time.sleep(0.02)
            try:
                yield sdir
            finally:
                lf.seek(0)
                msvcrt.locking(lf.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            while True:
                try:
                    fcntl.flock(lf.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() >= deadline:
                        raise TimeoutError("Timed out waiting for warcraft-sound state.lock")
                    time.sleep(0.02)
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


def write_state(sdir: Path, data: dict[str, Any], *, strict: bool = False) -> None:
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
        if strict:
            raise


def safe_float(val: Any, default: float, lo: float, hi: float) -> float:
    try:
        f = float(val)
        if not math.isfinite(f):
            return default
        return max(lo, min(hi, f))
    except (TypeError, ValueError):
        return default


def parse_duration_seconds(raw: str) -> float:
    """Parse snooze duration like '30m', '1h', '1h30m', '90s', or bare minutes '30'."""
    import re

    s = raw.strip().lower()
    if not s:
        raise ValueError("Empty duration. Examples: 30m, 1h, 1h30m, 90s, off")
    if re.fullmatch(r"\d+(?:\.\d+)?", s):
        secs = float(s) * 60.0
    else:
        parts = re.findall(r"(\d+(?:\.\d+)?)(h|m|s)", s)
        if not parts or "".join(f"{n}{u}" for n, u in parts) != s:
            raise ValueError(f"Invalid duration '{raw}'. Examples: 30m, 1h, 1h30m, 90s, off")
        mult = {"h": 3600.0, "m": 60.0, "s": 1.0}
        secs = sum(float(n) * mult[u] for n, u in parts)
    if not math.isfinite(secs) or secs < 1.0 or secs > 86400:
        raise ValueError(f"Duration '{raw}' must be between 1s and 24h.")
    return secs


def get_snooze_remaining(st: dict[str, Any], now: float | None = None) -> float:
    until = safe_float(st.get("snooze_until"), 0.0, 0.0, 1e18)
    cur = time.time() if now is None else now
    rem = until - cur
    return rem if rem > 0 else 0.0


def set_snooze(duration_sec: float | None) -> float:
    """Set snooze for duration_sec (or clear when None/<=0). Returns snooze_until epoch (0.0 if cleared)."""
    with state_lock(timeout_sec=1.5) as sdir:
        st = read_state(sdir)
        if duration_sec is None or duration_sec <= 0:
            st.pop("snooze_until", None)
            write_state(sdir, st, strict=True)
            return 0.0
        until = round(time.time() + duration_sec, 3)
        st["snooze_until"] = until
        write_state(sdir, st, strict=True)
        return until


def read_snooze_remaining() -> float:
    try:
        st = read_state(state_dir())
        return get_snooze_remaining(st)
    except Exception:
        return 0.0


def _is_macos_mic_active() -> bool:
    """Detect active macOS microphone input via CoreAudio (0 TCC prompts, zero output false positives)."""
    import ctypes

    class AudioObjectPropertyAddress(ctypes.Structure):
        _fields_ = [
            ("mSelector", ctypes.c_uint32),
            ("mScope", ctypes.c_uint32),
            ("mElement", ctypes.c_uint32),
        ]

    def fourcc(code: str) -> int:
        b = code.encode("ascii")
        return (b[0] << 24) | (b[1] << 16) | (b[2] << 8) | b[3]

    ca = ctypes.CDLL("/System/Library/Frameworks/CoreAudio.framework/CoreAudio")
    ca.AudioObjectGetPropertyDataSize.argtypes = [
        ctypes.c_uint32,
        ctypes.POINTER(AudioObjectPropertyAddress),
        ctypes.c_uint32,
        ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_uint32),
    ]
    ca.AudioObjectGetPropertyDataSize.restype = ctypes.c_int32
    ca.AudioObjectGetPropertyData.argtypes = [
        ctypes.c_uint32,
        ctypes.POINTER(AudioObjectPropertyAddress),
        ctypes.c_uint32,
        ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_uint32),
        ctypes.c_void_p,
    ]
    ca.AudioObjectGetPropertyData.restype = ctypes.c_int32

    k_system = 1
    k_scope_global = fourcc("glob")
    k_scope_input = fourcc("inpt")
    k_scope_output = fourcc("outp")
    max_hal_bytes = 1024 * 1024

    def get_u32_array(obj_id: int, selector: int, scope: int) -> list[int] | None:
        addr = AudioObjectPropertyAddress(selector, scope, 0)
        size = ctypes.c_uint32(0)
        if ca.AudioObjectGetPropertyDataSize(obj_id, ctypes.byref(addr), 0, None, ctypes.byref(size)) != 0:
            return None
        if size.value == 0:
            return []
        if size.value > max_hal_bytes:
            return None
        n = size.value // ctypes.sizeof(ctypes.c_uint32)
        if n == 0:
            return []
        arr = (ctypes.c_uint32 * n)()
        actual = ctypes.c_uint32(ctypes.sizeof(arr))
        if ca.AudioObjectGetPropertyData(obj_id, ctypes.byref(addr), 0, None, ctypes.byref(actual), arr) != 0:
            return None
        count = min(n, actual.value // ctypes.sizeof(ctypes.c_uint32))
        return [int(arr[i]) for i in range(count) if arr[i] != 0]

    def get_u32(obj_id: int, selector: int, scope: int) -> int | None:
        addr = AudioObjectPropertyAddress(selector, scope, 0)
        val = ctypes.c_uint32(0)
        sz = ctypes.c_uint32(ctypes.sizeof(val))
        if ca.AudioObjectGetPropertyData(obj_id, ctypes.byref(addr), 0, None, ctypes.byref(sz), ctypes.byref(val)) != 0:
            return None
        if sz.value < ctypes.sizeof(val):
            return None
        return int(val.value)

    # Primary (macOS 14.2+): per-process input I/O (`prs#` + `piri`) avoids duplex output false positives (e.g. music on AirPods)
    procs = get_u32_array(k_system, fourcc("prs#"), k_scope_global)
    if procs is not None:
        k_is_running_input = fourcc("piri")
        for proc_id in procs:
            if get_u32(proc_id, k_is_running_input, k_scope_global):
                return True
        return False

    # Fallback (macOS < 14.2): check dedicated input-only devices (in_streams > 0 and out_streams == 0)
    devs = get_u32_array(k_system, fourcc("dev#"), k_scope_global)
    if not devs:
        return False
    k_streams = fourcc("stm#")
    k_running = fourcc("gone")
    for dev in devs:
        in_streams = get_u32_array(dev, k_streams, k_scope_input)
        if not in_streams:
            continue
        out_streams = get_u32_array(dev, k_streams, k_scope_output)
        if out_streams:
            continue
        if get_u32(dev, k_running, k_scope_global):
            return True
    return False


def _is_linux_mic_active() -> bool:
    """Detect active microphone capture on Linux via /proc/asound or pactl (PipeWire/PulseAudio)."""
    asound = Path("/proc/asound")
    if asound.is_dir():
        try:
            for status_file in asound.glob("card*/pcm*c/sub*/status"):
                try:
                    txt = status_file.read_text(encoding="utf-8", errors="ignore")
                    if "state: RUNNING" in txt:
                        return True
                except OSError:
                    continue
        except OSError:
            pass

    if pactl := shutil.which("pactl"):
        try:
            res = subprocess.run(
                [pactl, "list", "short", "sources"],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=0.4,
                env=sanitized_linux_env(),
            )
            if res.returncode == 0:
                for line in res.stdout.splitlines():
                    cols = line.split("\t") if "\t" in line else line.split()
                    if len(cols) >= 5 and cols[-1].strip().upper() == "RUNNING" and not cols[1].strip().endswith(".monitor"):
                        return True
        except Exception:
            pass
    return False


def is_call_or_mic_active() -> bool:
    """Return True if an active microphone input stream is detected (fail-open False on error)."""
    try:
        system = platform.system()
        if system == "Darwin":
            return _is_macos_mic_active()
        if system == "Linux":
            return _is_linux_mic_active()
    except Exception as exc:
        debug_log(f"Mic detection failed (failing open): {exc}")
    return False


def load_config(catalog: dict[str, Any]) -> dict[str, Any]:
    cfg = dict(DEFAULT_CONFIG)
    if os.environ.get("WARCRAFT_NOTIFY_CONFIG"):
        candidates: list[Path] = [xdg_config_path()]
    else:
        candidates = [xdg_config_path()]
        default_cfg = Path.home() / ".config" / PLUGIN_NAME / "config.json"
        if default_cfg not in candidates:
            candidates.append(default_cfg)
        if plugin_data := os.environ.get("PLUGIN_DATA"):
            candidates.append(Path(plugin_data).expanduser() / "config.json")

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
    if not isinstance(cfg.get("babylonLanguages"), list):
        cfg["babylonLanguages"] = []
    return cfg


def read_existing_config_strict(cfg_path: Path | None = None) -> dict[str, Any]:
    path = cfg_path or xdg_config_path()
    data = dict(DEFAULT_CONFIG)
    if not path.is_file():
        return data
    loaded = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict):
        raise ValueError("config root must be a JSON object")
    data.update(loaded)
    return data


def save_config(data: dict[str, Any], cfg_path: Path | None = None) -> Path:
    path = cfg_path or xdg_config_path()
    target = path.resolve(strict=False) if path.is_symlink() else path
    target.parent.mkdir(parents=True, exist_ok=True)
    orig_mode: int | None = None
    if target.exists():
        try:
            orig_mode = stat.S_IMODE(target.stat().st_mode)
        except OSError:
            orig_mode = None
    fd, tmp_name = tempfile.mkstemp(prefix=".config.", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False, allow_nan=False)
            f.write("\n")
        if orig_mode is not None and platform.system() != "Windows":
            try:
                os.chmod(tmp_name, orig_mode)
            except OSError:
                pass
        os.replace(tmp_name, target)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    return path


def sound_search_dirs() -> list[Path]:
    dirs = [xdg_sounds_dir()]
    default_dir = Path.home() / ".local" / "share" / PLUGIN_NAME / "sounds"
    if default_dir not in dirs:
        dirs.append(default_dir)
    if plugin_data := os.environ.get("PLUGIN_DATA"):
        dirs.append(Path(plugin_data).expanduser() / "sounds")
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
        else normalize_lang(str(cfg.get("language") or "babylon"), catalog)
    )
    faction = (faction_override or str(cfg.get("faction") or "random")).strip().lower()
    include_ready = bool(cfg.get("includeReady", False))

    if lang == "babylon":
        raw_pool = cfg.get("babylonLanguages")
        pool_set: set[str] = set()
        if isinstance(raw_pool, list):
            for entry in raw_pool:
                resolved = normalize_lang(str(entry), catalog, strict=True)
                if resolved and resolved != "babylon":
                    pool_set.add(resolved)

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
    allow_r = include_ready or not eligible_voices(lmeta, allow_ready=False)
    pick = pick_voice_in_lang(lang, lmeta, faction, dirs, allow_ready=allow_r)
    if pick is None:
        return None, lang, "", "", ""
    path, vkey, quote, translation = pick
    return path, lang, vkey, quote, translation


def trigger_background_fetch(lang: str, cfg: dict[str, Any] | None = None) -> None:
    fetch_py = SCRIPT_DIR / "fetch.py"
    if not fetch_py.is_file():
        app_fetch = xdg_app_dir() / "scripts" / "fetch.py"
        if app_fetch.is_file():
            fetch_py = app_fetch
        else:
            return

    fetch_args: list[str] = ["--quiet"]
    stamp_key = lang or "babylon"
    if lang == "babylon" and cfg:
        raw_pool = cfg.get("babylonLanguages")
        if isinstance(raw_pool, list) and raw_pool:
            fetch_args.extend(["--include-ready", "--"])
            fetch_args.extend(str(x) for x in raw_pool)
            stamp_key = "pool-" + "_".join(str(x) for x in raw_pool)
        elif cfg.get("includeReady"):
            fetch_args.extend(["--include-ready", "--", "all"])
            stamp_key = "all-ready"
        else:
            fetch_args.extend(["--", "babylon"])
    elif lang and lang != "babylon":
        fetch_args.extend(["--include-ready", "--", lang])
    else:
        fetch_args.extend(["--", "babylon"])

    try:
        sdir = state_dir()
        safe_key = "".join(c if c.isalnum() or c in "-_." else "_" for c in stamp_key)[:64]
        stamp = sdir / f"fetching.{safe_key}"
        now = time.time()
        if stamp.is_file():
            age = now - stamp.stat().st_mtime
            if 0 <= age < 60:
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
        subprocess.Popen([sys.executable, str(fetch_py), *fetch_args], **kwargs)
    except Exception as exc:
        debug_log(f"Background fetch failed: {exc}")


def sanitized_linux_env() -> dict[str, str]:
    """Ensure C locale (fixes pw-play decimal comma bug), default XDG_RUNTIME_DIR, and strip AppImage LD_LIBRARY_PATH."""
    env = dict(os.environ)
    env["LC_ALL"] = "C"
    if not env.get("XDG_RUNTIME_DIR") and hasattr(os, "getuid"):
        candidate = f"/run/user/{os.getuid()}"
        if os.path.isdir(candidate):
            env["XDG_RUNTIME_DIR"] = candidate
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


def detect_audio_player() -> str | None:
    """Return the name/path of the primary audio backend available on this host."""
    system = platform.system()
    if system == "Darwin":
        if os.access("/usr/bin/afplay", os.X_OK):
            return "/usr/bin/afplay"
        return shutil.which("afplay")
    if system == "Linux":
        for tool in ("pw-play", "paplay", "ffplay", "mpv", "aplay"):
            if found := shutil.which(tool):
                return found
        if os.environ.get("WSL_DISTRO_NAME") and shutil.which("powershell.exe") and shutil.which("wslpath"):
            return "powershell.exe (WSL)"
        return None
    if system == "Windows":
        return shutil.which("powershell") or shutil.which("pwsh")
    return None


def detect_linux_mp3_player() -> str | None:
    if platform.system() != "Linux":
        return detect_audio_player()
    # pw-play relies on libsndfile >= 1.1 for MP3 (missing on Ubuntu 22.04), so prefer dedicated MP3 decoders
    for tool in ("ffplay", "mpv", "mpg123"):
        if found := shutil.which(tool):
            return found
    if os.environ.get("WSL_DISTRO_NAME") and shutil.which("powershell.exe") and shutil.which("wslpath"):
        return "powershell.exe (WSL)"
    return None


def play_detached(sound_path: Path, volume: float) -> bool:
    vol = max(0.0, min(1.0, volume))
    system = platform.system()
    resolved = sound_path.resolve()
    resolved_str = str(resolved)
    ext = resolved.suffix.lower()
    cmd: list[str] | None = None
    env: dict[str, str] | None = None

    if system == "Darwin":
        afplay = "/usr/bin/afplay" if os.access("/usr/bin/afplay", os.X_OK) else shutil.which("afplay")
        if afplay:
            cmd = [afplay, "-v", f"{vol:.2f}", resolved_str]
    elif system == "Linux":
        env = sanitized_linux_env()
        if ext == ".mp3":
            if shutil.which("ffplay"):
                cmd = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", "-volume", str(int(vol * 100)), resolved_str]
            elif shutil.which("mpv"):
                cmd = ["mpv", "--no-video", "--really-quiet", f"--volume={int(vol * 100)}", resolved_str]
            elif shutil.which("mpg123"):
                cmd = ["mpg123", "-q", "-f", str(int(vol * 32768)), resolved_str]
            elif shutil.which("pw-play"):
                cmd = ["pw-play", "--volume", f"{vol:.2f}", resolved_str]
        else:
            if shutil.which("pw-play"):
                cmd = ["pw-play", "--volume", f"{vol:.2f}", resolved_str]
            elif shutil.which("paplay"):
                cmd = ["paplay", f"--volume={int(vol * 65536)}", resolved_str]
            elif shutil.which("ffplay"):
                cmd = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", "-volume", str(int(vol * 100)), resolved_str]
            elif shutil.which("mpv"):
                cmd = ["mpv", "--no-video", "--really-quiet", f"--volume={int(vol * 100)}", resolved_str]
            elif shutil.which("aplay"):
                cmd = ["aplay", "-q", resolved_str]

        if not cmd and os.environ.get("WSL_DISTRO_NAME") and shutil.which("powershell.exe") and shutil.which("wslpath"):
            try:
                win_path = subprocess.check_output(
                    ["wslpath", "-w", resolved_str],
                    text=True,
                    timeout=2,
                ).strip()
            except Exception as exc:
                debug_log(f"wslpath failed: {exc}")
                return False
            env = dict(os.environ)
            env["WRC_SOUND_PATH"] = win_path
            wslenv_parts = [p for p in env.get("WSLENV", "").split(":") if p]
            if not any(p == "WRC_SOUND_PATH" or p.startswith("WRC_SOUND_PATH/") for p in wslenv_parts):
                wslenv_parts.append("WRC_SOUND_PATH")
            env["WSLENV"] = ":".join(wslenv_parts)
            script = (
                "Add-Type -AssemblyName presentationCore; "
                "$p = New-Object System.Windows.Media.MediaPlayer; "
                f"$p.Open([uri]([System.IO.Path]::GetFullPath($env:WRC_SOUND_PATH))); $p.Volume = {vol:.2f}; $p.Play(); "
                "Start-Sleep -Seconds 3; $p.Close()"
            )
            cmd = ["powershell.exe", "-STA", "-NoProfile", "-WindowStyle", "Hidden", "-Command", script]
    elif system == "Windows":
        ps = shutil.which("powershell") or shutil.which("pwsh")
        if ps:
            uri = resolved.as_uri().replace("'", "''")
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

    try:
        subprocess.Popen(cmd, **kwargs)
    except OSError as exc:
        debug_log(f"Audio spawn failed: {exc}")
        return False
    return True


def execute_play(
    cfg: dict[str, Any],
    catalog: dict[str, Any],
    *,
    lang_override: str | None = None,
    faction_override: str | None = None,
    respect_cooldown: bool = True,
    respect_enabled: bool = True,
    source: str = "cli",
) -> tuple[bool, Path | None, str, str, str, str]:
    """Acquire state lock, check enabled/cooldown, pick Babylon clip, play detached, update state."""
    if respect_enabled and not cfg.get("enabled", True):
        debug_log(f"[{source}] Skipped (disabled)")
        return False, None, "", "", "", ""

    with state_lock(timeout_sec=1.5) as sdir:
        st = read_state(sdir)
        now = time.time()
        if respect_enabled:
            snooze_rem = get_snooze_remaining(st, now)
            if snooze_rem > 0:
                debug_log(f"[{source}] Skipped (snoozed, {snooze_rem:.0f}s remaining)")
                return False, None, "", "", "", ""
        cooldown = safe_float(cfg.get("cooldownSec"), 2.0, 0.0, 3600.0)
        if respect_cooldown and cooldown > 0:
            last_played = safe_float(st.get("last_played"), 0.0, 0.0, 1e18)
            elapsed = now - last_played
            if 0 <= elapsed < cooldown:
                debug_log(f"[{source}] Skipped due to cooldown ({elapsed:.2f}s < {cooldown:.2f}s)")
                return False, None, "", "", "", ""

        last_lang = str(st.get("last_lang") or "")
        sound_path, resolved_lang, vkey, quote, translation = find_sound_file(
            cfg,
            catalog,
            lang_override=lang_override,
            faction_override=faction_override,
            last_lang=last_lang,
        )
        if not sound_path:
            if cfg.get("autoFetch", True):
                trigger_background_fetch(resolved_lang, cfg)
                debug_log(f"[{source}] Missing clip for '{resolved_lang}', triggered background fetch")
            else:
                debug_log(f"[{source}] Missing clip for '{resolved_lang}' (autoFetch disabled)")
            return False, None, resolved_lang, "", "", ""

        if respect_enabled and cfg.get("quietOnCalls", True) and is_call_or_mic_active():
            debug_log(f"[{source}] Skipped (active microphone/call detected by quietOnCalls)")
            return False, None, "", "", "", ""

        vol = safe_float(cfg.get("volume"), 0.75, 0.0, 1.0)
        if not play_detached(sound_path, vol):
            debug_log(f"[{source}] No audio player found")
            return False, sound_path, resolved_lang, vkey, quote, translation

        st["last_played"] = round(now, 3)
        st["last_source"] = source
        effective_lang = normalize_lang(lang_override or str(cfg.get("language") or "babylon"), catalog)
        if effective_lang == "babylon" and resolved_lang not in ("", "custom"):
            st["last_lang"] = resolved_lang
        write_state(sdir, st)
        debug_log(f"[{source}] Played [{resolved_lang}/{vkey}] {sound_path.name} (vol={vol:.2f})")
        return True, sound_path, resolved_lang, vkey, quote, translation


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
            all_voices = {"random"}
            for lmeta in catalog.get("languages", {}).values():
                all_voices.update(lmeta.get("voices", {}).keys())
            cand = args[0].strip().lower()
            if cand not in all_voices:
                print(
                    f"Unknown language or voice '{args[0]}'. Run `warcraft-sound list` to see valid options.",
                    file=sys.stderr,
                )
                return 1
            faction_override = cand
    elif len(args) >= 2:
        resolved = normalize_lang(args[0], catalog, strict=True)
        if resolved is None:
            print(f"Unknown language: {args[0]}", file=sys.stderr)
            return 1
        lang_override = resolved
        faction_override = args[1].strip().lower()

    played, sound_path, resolved_lang, vkey, quote, translation = execute_play(
        cfg,
        catalog,
        lang_override=lang_override,
        faction_override=faction_override,
        respect_cooldown=False,
        respect_enabled=False,
        source="test",
    )
    if not sound_path:
        fetch_arg = "babylon" if resolved_lang in ("", "babylon") else resolved_lang
        print(
            f"Sound not downloaded for '{resolved_lang or 'babylon'}'. Run: python3 {SCRIPT_DIR / 'fetch.py'} {fetch_arg}",
            file=sys.stderr,
        )
        return 1
    if not played:
        print("No supported audio player found on this system.", file=sys.stderr)
        return 1

    vol = safe_float(cfg.get("volume"), 0.75, 0.0, 1.0)
    flag = catalog.get("languages", {}).get(resolved_lang, {}).get("flag", "")
    tr_part = f" ({translation})" if translation and translation != quote else ""
    quote_part = f' — "{quote}"{tr_part}' if quote else ""
    prefix = f"{flag} " if flag else ""
    print(f"Playing {prefix}[{resolved_lang}/{vkey}] {sound_path.name}{quote_part} (volume={vol:.2f})")
    return 0
