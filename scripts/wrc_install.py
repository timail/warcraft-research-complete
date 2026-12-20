#!/usr/bin/env python3
"""Multi-provider installer, sync, doctor, and uninstaller for warcraft-research-complete."""

from __future__ import annotations

import errno
import json
import os
import platform
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import wrc_core as core  # noqa: E402

PLUGIN_NAME = core.PLUGIN_NAME
ALL_TARGETS = ("t3", "agy", "claude", "codex", "opencode", "cursor")
TARGET_ALIASES: dict[str, tuple[str, ...]] = {
    "t3": ("t3",),
    "t3-antigravity": ("t3",),
    "antigravity": ("t3", "agy"),
    "agy": ("agy",),
    "claude": ("claude",),
    "claude-code": ("claude",),
    "claudeagent": ("claude",),
    "codex": ("codex",),
    "opencode": ("opencode",),
    "cursor": ("cursor",),
    "cursor-agent": ("cursor",),
}
DRIVER_TO_TARGET = {
    "antigravity": "t3",
    "claudeagent": "claude",
    "claude": "claude",
    "codex": "codex",
    "opencode": "opencode",
    "cursor": "cursor",
}
# Matches pingdotgg/t3code packages/contracts/src/settings.ts defaults when `enabled` is omitted
DEFAULT_ENABLED_DRIVERS = {"codex", "claudeagent", "claude"}
DEFAULT_DISABLED_DRIVERS = {"antigravity", "opencode", "cursor", "pi", "kiro", "fx", "muse"}


def t3_userdata_dir() -> Path:
    base = Path(os.environ.get("T3CODE_HOME") or (Path.home() / ".t3")).expanduser()
    return base / "userdata"


def local_bin_dir() -> Path:
    if env_bin := os.environ.get("WARCRAFT_NOTIFY_BIN_DIR"):
        return Path(env_bin).expanduser()
    return Path.home() / ".local" / "bin"


def agy_global_plugins_dir() -> Path:
    return Path.home() / ".gemini" / "config" / "plugins"


def _expand(raw: str) -> Path:
    return Path(os.path.expanduser(raw.strip())).resolve(strict=False)


def _env_lookup(env_list: Any, key: str) -> str | None:
    if isinstance(env_list, list):
        for item in env_list:
            if isinstance(item, dict) and item.get("name") == key and isinstance(item.get("value"), str):
                val = item["value"].strip()
                if val:
                    return val
    elif isinstance(env_list, dict):
        val = env_list.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return None


def _is_instance_enabled(driver: str, inst: dict[str, Any], cfg: dict[str, Any]) -> bool:
    if "enabled" in inst and isinstance(inst["enabled"], bool):
        if not inst["enabled"]:
            return False
    if "enabled" in cfg and isinstance(cfg["enabled"], bool):
        return cfg["enabled"]
    if "enabled" in inst and isinstance(inst["enabled"], bool):
        return inst["enabled"]
    if driver in DEFAULT_ENABLED_DRIVERS:
        return True
    if driver in DEFAULT_DISABLED_DRIVERS:
        return False
    return True


def inspect_t3_settings(*, include_disabled: bool = False) -> dict[str, Any]:
    """Read ~/.t3/userdata/settings.json safely (read-only) to discover enabled drivers & custom homes."""
    settings_path = t3_userdata_dir() / "settings.json"
    result: dict[str, Any] = {
        "exists": settings_path.is_file(),
        "path": settings_path,
        "enabled_drivers": set(),
        "claude_homes": [],
        "codex_homes": [],
        "codex_shadow_homes": [],
        "opencode_homes": [],
        "cursor_homes": [],
        "error": None,
    }
    if not settings_path.is_file():
        return result
    try:
        data = json.loads(settings_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            result["error"] = "settings.json root is not a JSON object"
            return result

        instances = data.get("providerInstances")
        if not isinstance(instances, dict):
            # Fallback to legacy `providers` map if present
            legacy = data.get("providers")
            instances = legacy if isinstance(legacy, dict) else {}

        for inst_id, inst in instances.items():
            if not isinstance(inst, dict):
                continue
            cfg = inst.get("config") if isinstance(inst.get("config"), dict) else {}
            driver_raw = str(inst.get("driver") or inst_id or "").strip()
            if not driver_raw:
                continue
            driver = driver_raw.lower()
            enabled = _is_instance_enabled(driver, inst, cfg)
            if enabled:
                result["enabled_drivers"].add(driver)
            if not enabled and not include_disabled:
                continue

            env_list = inst.get("environment")
            if driver in ("claudeagent", "claude"):
                hp = cfg.get("homePath")
                if isinstance(hp, str) and hp.strip():
                    result["claude_homes"].append(_expand(hp))
                elif env_hp := _env_lookup(env_list, "CLAUDE_CONFIG_DIR"):
                    result["claude_homes"].append(_expand(env_hp))
                else:
                    result["claude_homes"].append(_expand("~/.claude"))
            elif driver == "codex":
                hp = cfg.get("homePath")
                if isinstance(hp, str) and hp.strip():
                    result["codex_homes"].append(_expand(hp))
                elif env_hp := _env_lookup(env_list, "CODEX_HOME"):
                    result["codex_homes"].append(_expand(env_hp))
                else:
                    result["codex_homes"].append(_expand("~/.codex"))
                shp = cfg.get("shadowHomePath")
                if isinstance(shp, str) and shp.strip():
                    result["codex_shadow_homes"].append(_expand(shp))
            elif driver == "opencode":
                if env_hp := _env_lookup(env_list, "OPENCODE_CONFIG_DIR"):
                    result["opencode_homes"].append(_expand(env_hp))
                elif env_xdg := _env_lookup(env_list, "XDG_CONFIG_HOME"):
                    result["opencode_homes"].append(_expand(env_xdg) / "opencode")
                else:
                    xdg = os.environ.get("XDG_CONFIG_HOME")
                    base = _expand(xdg) if xdg else (Path.home() / ".config")
                    result["opencode_homes"].append(base / "opencode")
            elif driver == "cursor":
                hp = cfg.get("homePath")
                if isinstance(hp, str) and hp.strip():
                    result["cursor_homes"].append(_expand(hp))
                elif env_hp := _env_lookup(env_list, "CURSOR_CONFIG_DIR"):
                    result["cursor_homes"].append(_expand(env_hp))
                else:
                    result["cursor_homes"].append(_expand("~/.cursor"))
    except Exception as exc:
        result["error"] = str(exc)
    return result


def _dedupe_paths(paths: list[Path]) -> list[Path]:
    seen: set[str] = set()
    out: list[Path] = []
    for p in paths:
        key = os.path.realpath(str(p))
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


def _safe_child_dirs(base: Path) -> list[Path]:
    if not base.is_dir() or base.is_symlink():
        return []
    base_real = base.resolve()
    out: list[Path] = []
    for entry in sorted(base.iterdir()):
        if entry.is_symlink() or not entry.is_dir():
            continue
        try:
            entry_real = entry.resolve()
            if not entry_real.is_relative_to(base_real):
                continue
        except (OSError, ValueError):
            continue
        out.append(entry)
    return out


def discover_providers(t3_info: dict[str, Any]) -> dict[str, list[Path]]:
    """Return discovered config/profile directories per provider target."""
    t3_agy_dir = t3_userdata_dir() / "providers" / "antigravity"
    t3_profiles: list[Path] = []
    for entry in _safe_child_dirs(t3_agy_dir):
        cfg_dir = entry / "config"
        if cfg_dir.is_dir() and not cfg_dir.is_symlink():
            t3_profiles.append(cfg_dir / "plugins" / PLUGIN_NAME)

    agy_homes: list[Path] = []
    agy_dir = Path.home() / ".gemini" / "config"
    if agy_dir.is_dir() or shutil.which("agy"):
        agy_homes.append(agy_global_plugins_dir() / PLUGIN_NAME)

    claude_homes: list[Path] = list(t3_info["claude_homes"])
    if env_cc := os.environ.get("CLAUDE_CONFIG_DIR"):
        claude_homes.append(_expand(env_cc))
    default_claude = Path.home() / ".claude"
    if default_claude.is_dir() or shutil.which("claude"):
        claude_homes.append(default_claude)

    codex_homes: list[Path] = list(t3_info["codex_homes"])
    if env_cx := os.environ.get("CODEX_HOME"):
        codex_homes.append(_expand(env_cx))
    default_codex = Path.home() / ".codex"
    if default_codex.is_dir() or shutil.which("codex"):
        codex_homes.append(default_codex)

    opencode_homes: list[Path] = list(t3_info["opencode_homes"])
    if env_oc := os.environ.get("OPENCODE_CONFIG_DIR"):
        opencode_homes.append(_expand(env_oc))
    xdg_cfg = Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config")).expanduser()
    default_oc = xdg_cfg / "opencode"
    if default_oc.is_dir() or shutil.which("opencode"):
        opencode_homes.append(default_oc)

    cursor_homes: list[Path] = list(t3_info.get("cursor_homes") or [])
    if env_cur := os.environ.get("CURSOR_CONFIG_DIR"):
        cursor_homes.append(_expand(env_cur))
    default_cursor = Path.home() / ".cursor"
    if default_cursor.is_dir() or shutil.which("cursor") or shutil.which("cursor-agent"):
        cursor_homes.append(default_cursor)

    return {
        "t3": _dedupe_paths(t3_profiles),
        "agy": _dedupe_paths(agy_homes),
        "claude": _dedupe_paths(claude_homes),
        "codex": _dedupe_paths(codex_homes),
        "opencode": _dedupe_paths(opencode_homes),
        "cursor": _dedupe_paths(cursor_homes),
    }


def _create_backup_once(src: Path, bak: Path) -> bool:
    """Create a one-time backup without a 0644 permission window or symlink-clobber race."""
    src_target = src.resolve(strict=False) if src.is_symlink() else src
    if not src_target.is_file():
        return False
    try:
        st = os.lstat(str(src_target))
        mode = stat.S_IMODE(st.st_mode) & 0o666
        if mode == 0:
            mode = 0o600
    except OSError:
        mode = 0o600

    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        fd = os.open(str(bak), flags, mode)
    except FileExistsError:
        return False
    except OSError:
        return False
    try:
        data = src_target.read_bytes()
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        return True
    except Exception:
        try:
            bak.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _atomic_write_text(path: Path, text: str, *, mode: int | None = None) -> None:
    # Preserve dotfile manager symlinks (GNU Stow / chezmoi) by replacing the resolved target.
    target = path.resolve(strict=False) if path.is_symlink() else path
    target.parent.mkdir(parents=True, exist_ok=True)
    orig_mode: int | None = mode
    if orig_mode is None and target.exists():
        try:
            orig_mode = stat.S_IMODE(target.stat().st_mode)
        except OSError:
            orig_mode = None
    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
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


def _remove_path_safe(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink(missing_ok=True)
    elif path.is_dir():
        shutil.rmtree(path)


def copy_tree_atomic(
    src_root: Path,
    dest: Path,
    *,
    include_adapters: bool = True,
    dry_run: bool = False,
) -> str:
    src_real = os.path.realpath(str(src_root))
    dest_real = os.path.realpath(str(dest)) if (dest.exists() or dest.is_symlink()) else ""
    if dest_real and src_real == dest_real:
        return "same"
    if dry_run:
        return "dry-run"

    dest.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=f".{PLUGIN_NAME}.stage.", dir=str(dest.parent)))
    if platform.system() != "Windows":
        try:
            os.chmod(stage, 0o755)
        except OSError:
            pass

    def _ignore_files(directory: str, names: list[str]) -> set[str]:
        ignored: set[str] = set()
        for n in names:
            p = Path(directory) / n
            if p.is_symlink():
                ignored.add(n)
            elif n in ("__pycache__", ".DS_Store") or n.endswith((".pyc", ".pyo", ".tmp", ".bak")):
                ignored.add(n)
            elif ".tmp." in n:
                ignored.add(n)
        return ignored

    try:
        for fname in ("plugin.json", "hooks.json", "README.md", "LICENSE"):
            src_f = src_root / fname
            if src_f.is_file() and not src_f.is_symlink():
                shutil.copy2(src_f, stage / fname)

        dirs_to_copy = ["assets", "scripts", "skills"]
        if include_adapters:
            dirs_to_copy.append("adapters")

        for dname in dirs_to_copy:
            src_d = src_root / dname
            if src_d.is_dir() and not src_d.is_symlink():
                shutil.copytree(src_d, stage / dname, ignore=_ignore_files)
            elif dname == "adapters" and (dest / "adapters").is_dir() and not (dest / "adapters").is_symlink():
                # Never wipe existing adapters/ when syncing from a copy lacking adapters/
                shutil.copytree(dest / "adapters", stage / "adapters", ignore=_ignore_files)

        scripts_dir = stage / "scripts"
        if scripts_dir.is_dir():
            for script in scripts_dir.iterdir():
                if script.suffix in (".sh", ".py") and script.is_file():
                    try:
                        os.chmod(script, stat.S_IMODE(script.stat().st_mode) | 0o755)
                    except OSError:
                        pass

        backup: Path | None = None
        if dest.exists() or dest.is_symlink():
            backup = dest.parent / f".{PLUGIN_NAME}.old.{os.getpid()}.{os.urandom(4).hex()}"
            try:
                os.replace(dest, backup)
            except OSError as exc:
                if exc.errno in (errno.EXDEV, errno.EBUSY):
                    _remove_path_safe(dest)
                    backup = None
                else:
                    raise
        try:
            os.replace(stage, dest)
        except Exception:
            if backup and (backup.exists() or backup.is_symlink()) and not (dest.exists() or dest.is_symlink()):
                os.replace(backup, dest)
            raise
        if backup and (backup.exists() or backup.is_symlink()):
            _remove_path_safe(backup)
        return "installed"
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def rewrite_installed_agy_hooks(plugin_dir: Path, python_bin: str, play_script: Path, *, dry_run: bool = False) -> None:
    """Point installed Antigravity hooks.json to GUI-safe absolute python3 & play-sound.py."""
    if dry_run:
        return
    hooks_path = plugin_dir / "hooks.json"
    if not hooks_path.is_file():
        return
    cmd = build_hook_command(python_bin, play_script, "antigravity")
    doc = {
        PLUGIN_NAME: {
            "Stop": [
                {
                    "type": "command",
                    "command": cmd,
                    "timeout": 5,
                }
            ]
        }
    }
    _atomic_write_text(hooks_path, json.dumps(doc, indent=2, ensure_ascii=False) + "\n", mode=0o644)


def install_cli_shim(app_dir: Path, python_bin: str, *, dry_run: bool = False) -> Path:
    bin_dir = local_bin_dir()
    shim = bin_dir / "warcraft-sound"
    if dry_run:
        return shim
    cli_py = app_dir / "scripts" / "wrc_cli.py"
    content = (
        "#!/bin/sh\n"
        'PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.bun/bin:$PATH"\n'
        "export PATH\n"
        f"PY={shlex.quote(python_bin)}\n"
        '[ -x "$PY" ] || PY="python3"\n'
        f'exec "$PY" {shlex.quote(str(cli_py))} "$@"\n'
    )
    _atomic_write_text(shim, content, mode=0o755)
    return shim


def is_managed_hook_command(cmd: Any) -> bool:
    if not isinstance(cmd, str):
        return False
    return "--wrc-managed" in cmd or ("warcraft-research-complete" in cmd and "play-sound.py" in cmd)


def build_hook_command(python_bin: str, play_script: Path, source: str) -> str:
    argv = [python_bin, "-S", "-B", str(play_script), "--source", source, "--wrc-managed"]
    if platform.system() == "Windows":
        return subprocess.list2cmdline(argv)
    return " ".join(shlex.quote(a) for a in argv)


def _clean_managed_handlers(doc: dict[str, Any], event_name: str) -> tuple[dict[str, Any], int]:
    """Remove all wrc-managed command entries from doc['hooks'][event_name], preserving user groups."""
    removed = 0
    hooks = doc.get("hooks")
    if not isinstance(hooks, dict):
        return doc, 0
    groups = hooks.get(event_name)
    if not isinstance(groups, list):
        return doc, 0

    new_groups: list[Any] = []
    for group in groups:
        if not isinstance(group, dict):
            new_groups.append(group)
            continue
        handlers = group.get("hooks")
        if not isinstance(handlers, list):
            new_groups.append(group)
            continue
        group_removed = 0
        kept: list[Any] = []
        for h in handlers:
            if isinstance(h, dict) and is_managed_hook_command(h.get("command")):
                group_removed += 1
                removed += 1
            else:
                kept.append(h)
        if group_removed == 0:
            new_groups.append(group)
        elif kept:
            new_group = dict(group)
            new_group["hooks"] = kept
            new_groups.append(new_group)

    if removed == 0:
        return doc, 0

    new_hooks = dict(hooks)
    if new_groups:
        new_hooks[event_name] = new_groups
    else:
        new_hooks.pop(event_name, None)

    new_doc = dict(doc)
    if new_hooks:
        new_doc["hooks"] = new_hooks
    else:
        new_doc.pop("hooks", None)
    return new_doc, removed


def inspect_json_stop_hook(json_path: Path) -> str:
    """Return 'hooked', 'absent', or 'corrupt'."""
    if not json_path.is_file():
        return "absent"
    raw = json_path.read_text(encoding="utf-8", errors="replace")
    if not raw.strip():
        return "absent"
    try:
        loaded = json.loads(raw)
    except Exception:
        return "corrupt"
    if not isinstance(loaded, dict):
        return "corrupt"
    hooks = loaded.get("hooks")
    if hooks is None:
        return "absent"
    if not isinstance(hooks, dict):
        return "corrupt"
    groups = hooks.get("Stop")
    if groups is None:
        return "absent"
    if not isinstance(groups, list):
        return "corrupt"
    for group in groups:
        if not isinstance(group, dict):
            continue
        handlers = group.get("hooks")
        if not isinstance(handlers, list):
            continue
        for h in handlers:
            if isinstance(h, dict) and is_managed_hook_command(h.get("command")):
                return "hooked"
    return "absent"


def has_managed_json_stop_hook(json_path: Path) -> bool:
    return inspect_json_stop_hook(json_path) == "hooked"


def upsert_json_stop_hook(
    json_path: Path,
    command: str,
    *,
    dry_run: bool = False,
) -> tuple[str, str]:
    """Idempotently install/update a Stop command hook without custom keys (Serde/Zod safe)."""
    existed_before = json_path.is_file()
    doc: dict[str, Any] = {}
    if existed_before:
        raw = json_path.read_text(encoding="utf-8")
        if raw.strip():
            try:
                loaded = json.loads(raw)
            except Exception as exc:
                return "error", f"invalid JSON in {json_path} ({exc}); refusing to overwrite"
            if not isinstance(loaded, dict):
                return "error", f"{json_path} root must be a JSON object; refusing to overwrite"
            doc = loaded

    raw_hooks = doc.get("hooks")
    if raw_hooks is not None and not isinstance(raw_hooks, dict):
        return "error", f"{json_path} 'hooks' field is not a JSON object; refusing to overwrite"
    if isinstance(raw_hooks, dict):
        raw_stop = raw_hooks.get("Stop")
        if raw_stop is not None and not isinstance(raw_stop, list):
            return "error", f"{json_path} 'hooks.Stop' field is not a JSON array; refusing to overwrite"

    had_managed = has_managed_json_stop_hook(json_path) if existed_before else False
    cleaned, _ = _clean_managed_handlers(doc, "Stop")
    hooks = dict(cleaned.get("hooks") or {})
    stop_groups = list(hooks.get("Stop") or [])

    stop_groups.append(
        {
            "hooks": [
                {
                    "type": "command",
                    "command": command,
                    "timeout": 5,
                }
            ]
        }
    )
    hooks["Stop"] = stop_groups
    cleaned["hooks"] = hooks

    if dry_run:
        return "dry-run", str(json_path)

    # Back up user's pre-existing non-managed file once (never back up our own freshly created file)
    if existed_before and not had_managed:
        bak = Path(f"{json_path}.wrc.bak")
        _create_backup_once(json_path, bak)

    rendered = json.dumps(cleaned, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    _atomic_write_text(json_path, rendered)
    return "installed", str(json_path)


def remove_json_stop_hook(
    json_path: Path,
    *,
    delete_if_empty: bool = False,
    dry_run: bool = False,
) -> tuple[str, str]:
    if not json_path.is_file():
        return "absent", str(json_path)
    raw = json_path.read_text(encoding="utf-8")
    if not raw.strip():
        return "absent", str(json_path)
    try:
        loaded = json.loads(raw)
    except Exception as exc:
        return "error", f"invalid JSON in {json_path} ({exc}); skipped"
    if not isinstance(loaded, dict):
        return "error", f"{json_path} root is not a JSON object; skipped"

    cleaned, removed = _clean_managed_handlers(loaded, "Stop")
    if removed == 0:
        return "absent", str(json_path)
    if dry_run:
        return "dry-run", str(json_path)

    if delete_if_empty and not cleaned and not json_path.is_symlink():
        json_path.unlink(missing_ok=True)
        return "removed", f"{json_path} (removed empty file)"

    rendered = json.dumps(cleaned, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    _atomic_write_text(json_path, rendered)
    return "removed", str(json_path)


def _clean_cursor_managed_entries(doc: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """Remove wrc-managed entries from Cursor's flat `hooks.stop` array, preserving user entries."""
    removed = 0
    hooks = doc.get("hooks")
    if not isinstance(hooks, dict):
        return doc, 0
    entries = hooks.get("stop")
    if not isinstance(entries, list):
        return doc, 0

    kept: list[Any] = []
    for item in entries:
        if isinstance(item, dict) and is_managed_hook_command(item.get("command")):
            removed += 1
        else:
            kept.append(item)

    if removed == 0:
        return doc, 0

    new_hooks = dict(hooks)
    if kept:
        new_hooks["stop"] = kept
    else:
        new_hooks.pop("stop", None)

    new_doc = dict(doc)
    if new_hooks:
        new_doc["hooks"] = new_hooks
    else:
        new_doc.pop("hooks", None)
    return new_doc, removed


def inspect_cursor_stop_hook(json_path: Path) -> str:
    """Return 'hooked', 'absent', or 'corrupt' for Cursor ~/.cursor/hooks.json."""
    if not json_path.is_file():
        return "absent"
    raw = json_path.read_text(encoding="utf-8", errors="replace")
    if not raw.strip():
        return "absent"
    try:
        loaded = json.loads(raw)
    except Exception:
        return "corrupt"
    if not isinstance(loaded, dict):
        return "corrupt"
    hooks = loaded.get("hooks")
    if hooks is None:
        return "absent"
    if not isinstance(hooks, dict):
        return "corrupt"
    entries = hooks.get("stop")
    if entries is None:
        return "absent"
    if not isinstance(entries, list):
        return "corrupt"
    for item in entries:
        if isinstance(item, dict) and is_managed_hook_command(item.get("command")):
            return "hooked"
    return "absent"


def has_managed_cursor_stop_hook(json_path: Path) -> bool:
    return inspect_cursor_stop_hook(json_path) == "hooked"


def upsert_cursor_stop_hook(
    json_path: Path,
    command: str,
    *,
    dry_run: bool = False,
) -> tuple[str, str]:
    """Idempotently install/update Cursor's flat `{"version": 1, "hooks": {"stop": [{"command": ...}]}}`."""
    existed_before = json_path.is_file()
    doc: dict[str, Any] = {}
    if existed_before:
        raw = json_path.read_text(encoding="utf-8")
        if raw.strip():
            try:
                loaded = json.loads(raw)
            except Exception as exc:
                return "error", f"invalid JSON in {json_path} ({exc}); refusing to overwrite"
            if not isinstance(loaded, dict):
                return "error", f"{json_path} root must be a JSON object; refusing to overwrite"
            doc = loaded

    raw_hooks = doc.get("hooks")
    if raw_hooks is not None and not isinstance(raw_hooks, dict):
        return "error", f"{json_path} 'hooks' field is not a JSON object; refusing to overwrite"
    if isinstance(raw_hooks, dict):
        raw_stop = raw_hooks.get("stop")
        if raw_stop is not None and not isinstance(raw_stop, list):
            return "error", f"{json_path} 'hooks.stop' field is not a JSON array; refusing to overwrite"

    had_managed = has_managed_cursor_stop_hook(json_path) if existed_before else False
    cleaned, _ = _clean_cursor_managed_entries(doc)
    if "version" not in cleaned:
        cleaned = {"version": 1, **cleaned}
    hooks = dict(cleaned.get("hooks") or {})
    stop_list = list(hooks.get("stop") or [])
    stop_list.append({"command": command})
    hooks["stop"] = stop_list
    cleaned["hooks"] = hooks

    if dry_run:
        return "dry-run", str(json_path)

    if existed_before and not had_managed:
        bak = Path(f"{json_path}.wrc.bak")
        _create_backup_once(json_path, bak)

    rendered = json.dumps(cleaned, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    _atomic_write_text(json_path, rendered)
    return "installed", str(json_path)


def remove_cursor_stop_hook(json_path: Path, *, dry_run: bool = False) -> tuple[str, str]:
    if not json_path.is_file():
        return "absent", str(json_path)
    raw = json_path.read_text(encoding="utf-8")
    if not raw.strip():
        return "absent", str(json_path)
    try:
        loaded = json.loads(raw)
    except Exception as exc:
        return "error", f"invalid JSON in {json_path} ({exc}); skipped"
    if not isinstance(loaded, dict):
        return "error", f"{json_path} root is not a JSON object; skipped"

    cleaned, removed = _clean_cursor_managed_entries(loaded)
    if removed == 0:
        return "absent", str(json_path)
    if dry_run:
        return "dry-run", str(json_path)

    non_version_keys = [k for k in cleaned if k != "version"]
    if not non_version_keys and not json_path.is_symlink():
        json_path.unlink(missing_ok=True)
        return "removed", f"{json_path} (removed empty file)"
    if not non_version_keys and json_path.is_symlink():
        cleaned["hooks"] = {}

    rendered = json.dumps(cleaned, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    _atomic_write_text(json_path, rendered)
    return "removed", str(json_path)


def install_opencode_plugin(
    opencode_home: Path,
    template_path: Path,
    python_bin: str,
    play_script: Path,
    *,
    dry_run: bool = False,
) -> tuple[str, str]:
    dest = opencode_home / "plugins" / f"{PLUGIN_NAME}.js"
    if not template_path.is_file():
        return "error", f"OpenCode template missing: {template_path}"
    tpl = template_path.read_text(encoding="utf-8")
    replacements = {
        '"__WRC_PYTHON_BIN__"': json.dumps(python_bin),
        '"__WRC_PLAY_SCRIPT__"': json.dumps(str(play_script)),
    }
    pattern = re.compile("|".join(re.escape(k) for k in replacements))
    rendered = pattern.sub(lambda m: replacements[m.group(0)], tpl)
    if dry_run:
        return "dry-run", str(dest)
    # Remove any legacy v1.0 `plugin/` copy so OpenCode never double-loads us
    legacy = opencode_home / "plugin" / f"{PLUGIN_NAME}.js"
    if legacy.is_file() or legacy.is_symlink():
        legacy.unlink(missing_ok=True)
    _atomic_write_text(dest, rendered, mode=0o644)
    return "installed", str(dest)


def remove_opencode_plugin(opencode_home: Path, *, dry_run: bool = False) -> tuple[str, str]:
    removed_any = False
    removed_paths: list[str] = []
    for sub in ("plugins", "plugin"):
        p = opencode_home / sub / f"{PLUGIN_NAME}.js"
        if p.is_file() or p.is_symlink():
            removed_any = True
            removed_paths.append(str(p))
            if not dry_run:
                p.unlink(missing_ok=True)
    if not removed_any:
        return "absent", str(opencode_home / "plugins" / f"{PLUGIN_NAME}.js")
    return ("dry-run" if dry_run else "removed"), ", ".join(removed_paths)


def check_codex_config_toml(codex_home: Path) -> list[str]:
    """Read-only diagnostics for <CODEX_HOME>/config.toml (never mutates user TOML)."""
    warnings: list[str] = []
    toml_path = codex_home / "config.toml"
    if not toml_path.is_file():
        return warnings
    text = toml_path.read_text(encoding="utf-8", errors="replace")

    parsed: dict[str, Any] | None = None
    try:
        import tomllib  # type: ignore[import-not-found]

        parsed = tomllib.loads(text)
    except Exception:
        parsed = None

    if isinstance(parsed, dict):
        features = parsed.get("features")
        if isinstance(features, dict):
            hooks_val = features.get("hooks")
            legacy_val = features.get("codex_hooks")
            if hooks_val is False or (legacy_val is False and hooks_val is not True):
                warnings.append(
                    f"Codex hooks are disabled in {toml_path}. Remove 'hooks = false' or set '[features]\\nhooks = true' (older Codex: 'codex_hooks = true')."
                )
            elif legacy_val is True and hooks_val is None:
                warnings.append(
                    f"Codex deprecated '[features].codex_hooks' in {toml_path}; hooks are enabled by default in current Codex (remove it or use 'hooks = true')."
                )
        if isinstance(parsed.get("hooks"), dict) and parsed["hooks"] and (codex_home / "hooks.json").is_file():
            warnings.append(
                f"Both {toml_path} [hooks] and {codex_home / 'hooks.json'} define hooks; Codex warns when hooks exist in both."
            )
    else:
        if re.search(r"(?m)^\s*(?:codex_)?hooks\s*=\s*false\b", text):
            warnings.append(
                f"Codex hooks appear disabled in {toml_path}. Remove 'hooks = false' or set '[features]\\nhooks = true'."
            )
    return warnings


def _detect_already_hooked_targets(discovered: dict[str, list[Path]]) -> set[str]:
    hooked: set[str] = set()
    if discovered["t3"] and all((p / "hooks.json").is_file() for p in discovered["t3"]):
        hooked.add("t3")
    if discovered["agy"] and all((p / "hooks.json").is_file() for p in discovered["agy"]):
        hooked.add("agy")
    if discovered["claude"] and all(has_managed_json_stop_hook(h / "settings.json") for h in discovered["claude"]):
        hooked.add("claude")
    if discovered["codex"] and all(has_managed_json_stop_hook(h / "hooks.json") for h in discovered["codex"]):
        hooked.add("codex")
    if discovered["opencode"] and all((h / "plugins" / f"{PLUGIN_NAME}.js").is_file() for h in discovered["opencode"]):
        hooked.add("opencode")
    if discovered.get("cursor") and all(has_managed_cursor_stop_hook(h / "hooks.json") for h in discovered["cursor"]):
        hooked.add("cursor")
    return hooked


def _warn_if_t3_running() -> None:
    if shutil.which("pgrep"):
        try:
            res = subprocess.run(
                ["pgrep", "-if", "T3 Code"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=2,
            )
            if res.returncode == 0:
                print("  [note] T3 Code Desktop is currently running. Electron caches client-settings.json in memory;")
                print("         quit & reopen T3 Code (or toggle Settings -> General -> Thread notifications) so the change sticks.")
        except Exception:
            pass


def mute_t3_chime(
    t3_info: dict[str, Any],
    effective_hooked: set[str],
    *,
    force: bool = False,
    dry_run: bool = False,
) -> bool:
    cs = t3_userdata_dir() / "client-settings.json"
    if not cs.is_file():
        print(f"  [skip] T3 Code client-settings.json not found at {cs}")
        return True

    if not force:
        if t3_info.get("error"):
            print(f"  [skip] Cannot verify T3 provider coverage (invalid settings.json: {t3_info['error']}). Pass --mute-t3=force to override.")
            return True
        enabled_drivers: set[str] = set(t3_info.get("enabled_drivers") or set())
        if not effective_hooked:
            print("  [skip] Refusing to globally mute T3 Code chime because no T3 providers are hooked. Pass --mute-t3=force to override.")
            return True
        if not enabled_drivers:
            print("  [skip] Refusing to globally mute T3 Code chime because T3 settings.json has no verifiable enabled providers. Pass --mute-t3=force to override.")
            return True
        unhooked = [drv for drv in sorted(enabled_drivers) if DRIVER_TO_TARGET.get(drv) not in effective_hooked]
        if unhooked:
            print(
                f"  [skip] Refusing to globally mute T3 Code chime because enabled T3 provider(s) are not hooked: {', '.join(unhooked)}."
            )
            print("         Hook them first, or pass --mute-t3=force if you really want to silence T3 globally.")
            return True

    _warn_if_t3_running()
    try:
        data = json.loads(cs.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("root is not a JSON object")
    except Exception as exc:
        print(f"  [err] Invalid JSON in {cs} ({exc}); refusing to modify.", file=sys.stderr)
        return False

    target = data["settings"] if isinstance(data.get("settings"), dict) else data
    old = target.get("notificationMode")

    if old in (None, "sound"):
        new_mode = "off"
    elif old == "notifications-and-sound":
        new_mode = "notifications"
    else:
        print(f"  [ok] T3 Code notificationMode is already '{old}' (unchanged)")
        return True

    if dry_run:
        print(f"  [dry-run] Would set T3 Code notificationMode: '{old}' -> '{new_mode}'")
        return True

    bak = Path(f"{cs}.bak")
    _create_backup_once(cs, bak)

    target["notificationMode"] = new_mode
    _atomic_write_text(cs, json.dumps(data, separators=(",", ":"), ensure_ascii=False, allow_nan=False))
    print(f"  [ok] T3 Code notificationMode: '{old}' -> '{new_mode}' (backup preserved at {bak})")
    return True


def restore_t3_chime(*, dry_run: bool = False) -> bool:
    cs = t3_userdata_dir() / "client-settings.json"
    bak = Path(f"{cs}.bak")
    if not bak.is_file() or not cs.is_file():
        print(f"  [skip] No backup found at {bak}")
        return True
    _warn_if_t3_running()
    try:
        cur = json.loads(cs.read_text(encoding="utf-8"))
        old_doc = json.loads(bak.read_text(encoding="utf-8"))
        if not isinstance(cur, dict) or not isinstance(old_doc, dict):
            raise ValueError("JSON root must be an object")
    except Exception as exc:
        print(f"  [err] Invalid JSON in {cs} or {bak} ({exc}); cannot restore.", file=sys.stderr)
        return False

    cur_t = cur["settings"] if isinstance(cur.get("settings"), dict) else cur
    old_t = old_doc["settings"] if isinstance(old_doc.get("settings"), dict) else old_doc
    orig = old_t.get("notificationMode", "sound")
    if dry_run:
        print(f"  [dry-run] Would restore T3 Code notificationMode -> '{orig}'")
        return True
    cur_t["notificationMode"] = orig
    _atomic_write_text(cs, json.dumps(cur, separators=(",", ":"), ensure_ascii=False, allow_nan=False))
    print(f"  [ok] Restored T3 Code notificationMode -> '{orig}'")
    return True


def _parse_target_csv(raw: str) -> set[str]:
    out: set[str] = set()
    for part in raw.split(","):
        tok = part.strip().lower()
        if not tok:
            continue
        mapped = TARGET_ALIASES.get(tok)
        if not mapped:
            raise ValueError(f"Unknown provider target '{tok}'. Valid: t3, agy, antigravity, claude, codex, opencode, cursor")
        out.update(mapped)
    if not out:
        raise ValueError("Provider list cannot be empty. Valid: t3, agy, antigravity, claude, codex, opencode, cursor")
    return out


def _validate_audio_options(lang_arg: str, langs_arg: str, faction: str) -> None:
    catalog = core.load_catalog()
    if langs_arg:
        cleaned = langs_arg.strip()
        if cleaned.lower() not in ("all", "*"):
            parts = [p.strip() for p in cleaned.split(",") if p.strip()]
            if not parts:
                raise ValueError("Empty --langs list. Example: --langs en,ru,zh-cn or --langs all")
            for p in parts:
                res = core.normalize_lang(p, catalog, strict=True)
                if not res or res == "babylon":
                    valid = ", ".join(catalog["languages"].keys())
                    raise ValueError(f"Invalid language '{p}'. Supported: {valid}")
    elif lang_arg and lang_arg.strip().lower() != "all":
        res = core.normalize_lang(lang_arg, catalog, strict=True)
        if not res:
            valid = ", ".join(catalog["languages"].keys())
            raise ValueError(f"Invalid language '{lang_arg}'. Supported: babylon, all, {valid}")

    if faction:
        all_voices = {"random"}
        for lmeta in catalog["languages"].values():
            all_voices.update(lmeta["voices"].keys())
        if faction.strip().lower() not in all_voices:
            raise ValueError(f"Invalid voice '{faction}'. Supported: {', '.join(sorted(all_voices))}")


def _find_persistent_cli_on_path() -> str | None:
    """Return path to a trusted, non-venv `warcraft-sound` binary on PATH (e.g. Homebrew), or None."""
    for raw_dir in os.environ.get("PATH", "").split(os.pathsep):
        if not raw_dir or not os.path.isabs(raw_dir):
            continue
        abs_dir = os.path.abspath(raw_dir)
        if core._is_unsafe_path_dir(abs_dir):
            continue
        cand = os.path.join(abs_dir, "warcraft-sound")
        if os.path.isfile(cand) and os.access(cand, os.X_OK) and not core._is_shim_or_venv(cand):
            return cand
    return None


def _has_persistent_cli_on_path() -> bool:
    return _find_persistent_cli_on_path() is not None


def _is_package_managed_cli(cli_path: str | None) -> bool:
    if not cli_path:
        return False
    real = os.path.realpath(cli_path)
    return "/Cellar/" in real or "/homebrew/" in real or "/linuxbrew/" in real


def _configure_initial_audio(
    src_root: Path,
    *,
    lang_arg: str,
    langs_arg: str,
    faction: str,
    explicit_lang: bool,
    explicit_audio: bool,
    skip_fetch: bool,
    explicit_offline: bool,
    dry_run: bool,
) -> bool:
    """Configure audio only when config.json is missing or user explicitly passed language/voice/offline flags."""
    cfg_exists = core.xdg_config_path().is_file()
    if cfg_exists and not explicit_audio and not explicit_offline:
        return True

    if dry_run:
        if cfg_exists and not explicit_audio and explicit_offline:
            print("  [dry-run] Would set autoFetch=false (--offline / --skip-fetch)")
        elif cfg_exists and not explicit_lang and faction:
            print(f"  [dry-run] Would update voice only (faction={faction})")
        else:
            print(f"  [dry-run] Would configure audio (lang={lang_arg}, langs={langs_arg or 'default'}, faction={faction or 'default'})")
        return True

    # If config.json already exists and only --offline / --skip-fetch was passed, disable autoFetch without resetting lang
    if cfg_exists and not explicit_audio and explicit_offline:
        try:
            data = core.read_existing_config_strict()
        except Exception as exc:
            print(f"  [err] Invalid config at {core.xdg_config_path()}: {exc}", file=sys.stderr)
            return False
        data["autoFetch"] = False
        core.save_config(data)
        print("  Configured autoFetch: false (--skip-fetch / --offline)")
        return True

    # If config.json already exists and only --faction was passed, update ONLY faction without resetting language!
    if cfg_exists and not explicit_lang and faction:
        try:
            data = core.read_existing_config_strict()
        except Exception as exc:
            print(f"  [err] Invalid config at {core.xdg_config_path()}: {exc}", file=sys.stderr)
            return False
        data["faction"] = faction.strip().lower()
        if explicit_offline:
            data["autoFetch"] = False
        core.save_config(data)
        print(f"  Configured voice: {faction}")
        return True

    if skip_fetch:
        catalog = core.load_catalog()
        try:
            data = core.read_existing_config_strict()
        except Exception as exc:
            print(f"  [err] Invalid config at {core.xdg_config_path()}: {exc}", file=sys.stderr)
            return False
        if langs_arg:
            cleaned = langs_arg.strip()
            if cleaned.lower() in ("all", "*"):
                data["language"] = "babylon"
                data["babylonLanguages"] = []
                data["faction"] = "random"
            else:
                subset = [core.normalize_lang(p.strip(), catalog, strict=True) for p in cleaned.split(",") if p.strip()]
                subset = [s for s in subset if s and s != "babylon"]
                if len(subset) == 1:
                    data["language"] = subset[0]
                    data["babylonLanguages"] = []
                else:
                    data["language"] = "babylon"
                    data["babylonLanguages"] = subset
                    data["faction"] = "random"
        else:
            low = lang_arg.strip().lower()
            if low == "all":
                data["language"] = "babylon"
                data["babylonLanguages"] = []
                data["includeReady"] = True
                data["faction"] = "random"
            elif low in core.BABYLON_ALIASES:
                data["language"] = "babylon"
                data["babylonLanguages"] = []
                data["faction"] = "random"
            else:
                data["language"] = core.normalize_lang(low, catalog, strict=True) or "babylon"
        if faction:
            data["faction"] = faction.strip().lower()
        if explicit_offline:
            data["autoFetch"] = False
        core.save_config(data)
        note = "autoFetch=false" if explicit_offline else "hooks will auto-fetch when online"
        print(f"  Configured audio settings (--skip-fetch: skipped audio download, {note})")
        return True

    cli_py = src_root / "scripts" / "wrc_cli.py"
    fetch_py = src_root / "scripts" / "fetch.py"
    try:
        if langs_arg:
            res = subprocess.run([sys.executable, str(cli_py), "langs", langs_arg], stdout=subprocess.DEVNULL)
            if res.returncode != 0:
                print("  [warn] Audio download failed (offline?); saving config anyway — hooks will auto-fetch when online.", file=sys.stderr)
                return _configure_initial_audio(
                    src_root,
                    lang_arg=lang_arg,
                    langs_arg=langs_arg,
                    faction=faction,
                    explicit_lang=True,
                    explicit_audio=True,
                    skip_fetch=True,
                    explicit_offline=False,
                    dry_run=False,
                )
            print(f"  Configured languages: {langs_arg}")
        else:
            low = lang_arg.strip().lower()
            if low == "all":
                r1 = subprocess.run([sys.executable, str(fetch_py), "--all"])
                if r1.returncode != 0:
                    print("  [warn] Audio download incomplete (offline?); saving config anyway.", file=sys.stderr)
                    return _configure_initial_audio(
                        src_root,
                        lang_arg=lang_arg,
                        langs_arg="",
                        faction=faction,
                        explicit_lang=True,
                        explicit_audio=True,
                        skip_fetch=True,
                        explicit_offline=False,
                        dry_run=False,
                    )
                r2 = subprocess.run([sys.executable, str(cli_py), "include-ready", "on"], stdout=subprocess.DEVNULL)
                r3 = subprocess.run([sys.executable, str(cli_py), "babylon"], stdout=subprocess.DEVNULL)
                if r2.returncode != 0 or r3.returncode != 0:
                    return False
                print("  Configured mode: babylon (all clips downloaded + includeReady enabled)")
            elif low in core.BABYLON_ALIASES:
                res = subprocess.run([sys.executable, str(cli_py), "babylon"], stdout=subprocess.DEVNULL)
                if res.returncode != 0:
                    print("  [warn] Audio download failed (offline?); saving config anyway — hooks will auto-fetch when online.", file=sys.stderr)
                    return _configure_initial_audio(
                        src_root,
                        lang_arg="babylon",
                        langs_arg="",
                        faction=faction,
                        explicit_lang=True,
                        explicit_audio=True,
                        skip_fetch=True,
                        explicit_offline=False,
                        dry_run=False,
                    )
                print("  Configured mode: babylon (default — 7 authentic completion languages, no repeats)")
            else:
                res = subprocess.run([sys.executable, str(cli_py), "lang", low], stdout=subprocess.DEVNULL)
                if res.returncode != 0:
                    print("  [warn] Audio download failed (offline?); saving config anyway — hooks will auto-fetch when online.", file=sys.stderr)
                    return _configure_initial_audio(
                        src_root,
                        lang_arg=low,
                        langs_arg="",
                        faction=faction,
                        explicit_lang=True,
                        explicit_audio=True,
                        skip_fetch=True,
                        explicit_offline=False,
                        dry_run=False,
                    )
                print(f"  Configured language: {low}")

        if faction:
            res = subprocess.run([sys.executable, str(cli_py), "faction", faction], stdout=subprocess.DEVNULL)
            if res.returncode != 0:
                return False
            print(f"  Configured voice: {faction}")
    except OSError as exc:
        print(f"  [err] Failed configuring audio: {exc}", file=sys.stderr)
        return False
    return True


def _resolve_requested_targets(
    explicit_flags: set[str],
    only_targets: set[str],
    skip_targets: set[str],
    cli_only: bool,
) -> tuple[set[str], set[str]]:
    if cli_only:
        return set(), set()
    if only_targets:
        selected = set(only_targets) - skip_targets
        return selected, set(selected)
    if explicit_flags:
        selected = set(explicit_flags) - skip_targets
        return selected, set(selected)
    return set(ALL_TARGETS) - skip_targets, set()


def run_install_or_sync(
    src_root: Path,
    *,
    selected: set[str],
    explicit: set[str],
    workspace_dir: str = "",
    mute_mode: str = "",
    quiet: bool = False,
    dry_run: bool = False,
    configure_audio: bool = True,
    explicit_lang: bool = False,
    explicit_audio: bool = False,
    skip_fetch: bool = False,
    explicit_offline: bool = False,
    lang_arg: str = "babylon",
    langs_arg: str = "",
    faction: str = "",
    silent_output: bool = False,
) -> int:
    def log(msg: str) -> None:
        if not silent_output:
            print(msg)

    python_bin = core.resolve_python3()
    t3_info = inspect_t3_settings(include_disabled=False)
    discovered = discover_providers(t3_info)

    if configure_audio:
        ok = _configure_initial_audio(
            src_root,
            lang_arg=lang_arg,
            langs_arg=langs_arg,
            faction=faction,
            explicit_lang=explicit_lang,
            explicit_audio=explicit_audio,
            skip_fetch=skip_fetch,
            explicit_offline=explicit_offline,
            dry_run=dry_run,
        )
        if not ok:
            return 1

    if workspace_dir:
        ws_dest = Path(workspace_dir).expanduser().resolve() / ".agents" / "plugins" / PLUGIN_NAME
        status = copy_tree_atomic(src_root, ws_dest, include_adapters=True, dry_run=dry_run)
        rewrite_installed_agy_hooks(ws_dest, python_bin, ws_dest / "scripts" / "play-sound.py", dry_run=dry_run)
        log(f"  ✓ workspace  -> {ws_dest} ({status})")
        return 0

    # 1. Install/update provider-neutral XDG app directory + CLI shim (avoid shadowing Homebrew if installed via brew)
    app_dir = core.xdg_app_dir()
    app_status = copy_tree_atomic(src_root, app_dir, include_adapters=True, dry_run=dry_run)
    play_script = app_dir / "scripts" / "play-sound.py"
    oc_template = app_dir / "adapters" / "opencode" / f"{PLUGIN_NAME}.js"
    if not oc_template.is_file():
        oc_template = src_root / "adapters" / "opencode" / f"{PLUGIN_NAME}.js"
    pkg_cli = _find_persistent_cli_on_path()
    local_shim = local_bin_dir() / "warcraft-sound"
    log(f"  ✓ core app   -> {app_dir} ({app_status})")
    if not os.environ.get("WARCRAFT_NOTIFY_BIN_DIR") and _is_package_managed_cli(pkg_cli) and not local_shim.exists():
        log(f"  ✓ CLI binary -> {pkg_cli} (package-managed)")
    else:
        shim_path = install_cli_shim(app_dir, python_bin, dry_run=dry_run)
        log(f"  ✓ CLI shim   -> {shim_path} ({'dry-run' if dry_run else f'python={python_bin}'})")

    hooked_targets: set[str] = set()
    had_error = False

    # 2. Wire each target provider
    if "t3" in selected:
        t3_dests = discovered["t3"]
        if t3_dests:
            for dest in t3_dests:
                st = copy_tree_atomic(src_root, dest, include_adapters=True, dry_run=dry_run)
                rewrite_installed_agy_hooks(dest, python_bin, play_script, dry_run=dry_run)
                log(f"  ✓ antigravity (T3) -> {dest} ({st})")
            hooked_targets.add("t3")
        elif "t3" in explicit:
            log(f"  ○ antigravity (T3) -> no profiles found under {t3_userdata_dir() / 'providers' / 'antigravity'}")
        else:
            log("  ○ antigravity (T3) -> not found (run 'warcraft-sound sync' later)")

    if "agy" in selected:
        agy_dests = discovered["agy"]
        if agy_dests:
            for dest in agy_dests:
                st = copy_tree_atomic(src_root, dest, include_adapters=True, dry_run=dry_run)
                rewrite_installed_agy_hooks(dest, python_bin, play_script, dry_run=dry_run)
                log(f"  ✓ antigravity CLI  -> {dest} ({st})")
            hooked_targets.add("agy")
        elif "agy" in explicit:
            dest = agy_global_plugins_dir() / PLUGIN_NAME
            st = copy_tree_atomic(src_root, dest, include_adapters=True, dry_run=dry_run)
            rewrite_installed_agy_hooks(dest, python_bin, play_script, dry_run=dry_run)
            log(f"  ✓ antigravity CLI  -> {dest} ({st})")
            hooked_targets.add("agy")
        else:
            log("  ○ antigravity CLI  -> not found (run 'warcraft-sound sync' later)")

    if "claude" in selected:
        claude_homes = discovered["claude"]
        if not claude_homes and "claude" in explicit:
            claude_homes = [Path(os.environ.get("CLAUDE_CONFIG_DIR") or (Path.home() / ".claude")).expanduser()]
        if claude_homes:
            cmd = build_hook_command(python_bin, play_script, "claude")
            any_ok = False
            for home in claude_homes:
                st, detail = upsert_json_stop_hook(home / "settings.json", cmd, dry_run=dry_run)
                if st == "error":
                    print(f"  ✗ claude           -> {detail}", file=sys.stderr)
                    had_error = True
                else:
                    log(f"  ✓ claude           -> {detail} ({st})")
                    any_ok = True
            if any_ok:
                hooked_targets.add("claude")
        else:
            log("  ○ claude           -> not found (run 'warcraft-sound sync' later)")

    if "codex" in selected:
        codex_homes = discovered["codex"]
        if not codex_homes and "codex" in explicit:
            codex_homes = [Path(os.environ.get("CODEX_HOME") or (Path.home() / ".codex")).expanduser()]
        if codex_homes:
            cmd = build_hook_command(python_bin, play_script, "codex")
            any_ok = False
            for home in codex_homes:
                st, detail = upsert_json_stop_hook(home / "hooks.json", cmd, dry_run=dry_run)
                if st == "error":
                    print(f"  ✗ codex            -> {detail}", file=sys.stderr)
                    had_error = True
                else:
                    log(f"  ✓ codex            -> {detail} ({st})")
                    any_ok = True
                    for w in check_codex_config_toml(home):
                        log(f"    [warn] {w}")
            if any_ok:
                hooked_targets.add("codex")
        else:
            log("  ○ codex            -> not found (run 'warcraft-sound sync' later)")

    if "opencode" in selected:
        oc_homes = discovered["opencode"]
        if not oc_homes and "opencode" in explicit:
            if env_oc := os.environ.get("OPENCODE_CONFIG_DIR"):
                oc_homes = [_expand(env_oc)]
            else:
                xdg_cfg = Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config")).expanduser()
                oc_homes = [xdg_cfg / "opencode"]
        if oc_homes:
            any_ok = False
            for home in oc_homes:
                st, detail = install_opencode_plugin(home, oc_template, python_bin, play_script, dry_run=dry_run)
                if st == "error":
                    print(f"  ✗ opencode         -> {detail}", file=sys.stderr)
                    had_error = True
                else:
                    log(f"  ✓ opencode         -> {detail} ({st})")
                    any_ok = True
            if any_ok:
                hooked_targets.add("opencode")
        else:
            log("  ○ opencode         -> not found (run 'warcraft-sound sync' later)")

    if "cursor" in selected:
        cursor_homes = discovered.get("cursor") or []
        if not cursor_homes and "cursor" in explicit:
            cursor_homes = [Path(os.environ.get("CURSOR_CONFIG_DIR") or (Path.home() / ".cursor")).expanduser()]
        if cursor_homes:
            cmd = build_hook_command(python_bin, play_script, "cursor")
            any_ok = False
            for home in cursor_homes:
                st, detail = upsert_cursor_stop_hook(home / "hooks.json", cmd, dry_run=dry_run)
                if st == "error":
                    print(f"  ✗ cursor           -> {detail}", file=sys.stderr)
                    had_error = True
                else:
                    log(f"  ✓ cursor           -> {detail} ({st})")
                    any_ok = True
            if any_ok:
                hooked_targets.add("cursor")
        else:
            log("  ○ cursor           -> not found (run 'warcraft-sound sync' later)")

    # Antigravity-only PR #39082 transparency note
    enabled_drivers: set[str] = set(t3_info.get("enabled_drivers") or set())
    if "t3" in hooked_targets and enabled_drivers == {"antigravity"}:
        log(
            "  [note] Antigravity is your sole enabled T3 provider. Upcoming T3 PR #39082 may disable\n"
            "         Antigravity title/commit generation when plugins have hooks.json (enable a second\n"
            "         provider or use --workspace <dir> if that affects you)."
        )

    # 3. Optional coverage-gated T3 chime mute (unions newly hooked + already-hooked on disk)
    if mute_mode:
        effective_hooked = hooked_targets | _detect_already_hooked_targets(discovered)
        if not mute_t3_chime(t3_info, effective_hooked, force=(mute_mode == "force"), dry_run=dry_run):
            had_error = True

    # 4. PATH tip if no persistent `warcraft-sound` binary is already on PATH (e.g. Homebrew or ~/.local/bin)
    path_entries = [os.path.abspath(p) for p in os.environ.get("PATH", "").split(os.pathsep) if p]
    if not _has_persistent_cli_on_path() and os.path.abspath(str(local_bin_dir())) not in path_entries:
        log(f"  [tip] Add {local_bin_dir()} to your PATH to run `warcraft-sound` from anywhere.")

    if not dry_run:
        log("")
        log("Ready! Restart T3 Code / OpenCode (or open a new session) to activate Warcraft alerts.")
        if not quiet:
            test_script = play_script if play_script.is_file() else (src_root / "scripts" / "play-sound.py")
            subprocess.run([python_bin, str(test_script), "--test"], check=False)
        log("Manage anytime: warcraft-sound test | play | langs en,ru,zh-cn | sync | doctor | mute")

    return 1 if had_error else 0


def run_uninstall(
    *,
    selected: set[str],
    remove_core: bool = True,
    workspace_dir: str = "",
    restore_t3: bool = False,
    dry_run: bool = False,
) -> int:
    print(f"Uninstalling {PLUGIN_NAME}...")
    if workspace_dir:
        ws_dest = Path(workspace_dir).expanduser() / ".agents" / "plugins" / PLUGIN_NAME
        if ws_dest.exists() or ws_dest.is_symlink():
            if not dry_run:
                _remove_path_safe(ws_dest)
            print(f"  Removed {ws_dest}" if not dry_run else f"  [dry-run] Would remove {ws_dest}")
        return 0

    t3_info = inspect_t3_settings(include_disabled=True)
    discovered = discover_providers(t3_info)

    if "t3" in selected:
        t3_agy_dir = t3_userdata_dir() / "providers" / "antigravity"
        for entry in _safe_child_dirs(t3_agy_dir):
            dest = entry / "config" / "plugins" / PLUGIN_NAME
            if dest.exists() or dest.is_symlink():
                if not dry_run:
                    _remove_path_safe(dest)
                print(f"  Removed {dest}" if not dry_run else f"  [dry-run] Would remove {dest}")

    if "agy" in selected:
        dest = agy_global_plugins_dir() / PLUGIN_NAME
        if dest.exists() or dest.is_symlink():
            if not dry_run:
                _remove_path_safe(dest)
            print(f"  Removed {dest}" if not dry_run else f"  [dry-run] Would remove {dest}")

    if "claude" in selected:
        homes = _dedupe_paths(discovered["claude"] + [Path.home() / ".claude"])
        for home in homes:
            st, detail = remove_json_stop_hook(home / "settings.json", delete_if_empty=False, dry_run=dry_run)
            if st in ("removed", "dry-run"):
                print(f"  Removed claude hook -> {detail}" if st == "removed" else f"  [dry-run] Would remove claude hook -> {detail}")
            elif st == "error":
                print(f"  [warn] {detail}", file=sys.stderr)

    if "codex" in selected:
        homes = _dedupe_paths(discovered["codex"] + [Path.home() / ".codex"])
        for home in homes:
            st, detail = remove_json_stop_hook(home / "hooks.json", delete_if_empty=True, dry_run=dry_run)
            if st in ("removed", "dry-run"):
                print(f"  Removed codex hook  -> {detail}" if st == "removed" else f"  [dry-run] Would remove codex hook -> {detail}")
            elif st == "error":
                print(f"  [warn] {detail}", file=sys.stderr)

    if "cursor" in selected:
        homes = _dedupe_paths((discovered.get("cursor") or []) + [Path.home() / ".cursor"])
        for home in homes:
            st, detail = remove_cursor_stop_hook(home / "hooks.json", dry_run=dry_run)
            if st in ("removed", "dry-run"):
                print(f"  Removed cursor hook -> {detail}" if st == "removed" else f"  [dry-run] Would remove cursor hook -> {detail}")
            elif st == "error":
                print(f"  [warn] {detail}", file=sys.stderr)

    if "opencode" in selected:
        xdg_cfg = Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config")).expanduser()
        homes = _dedupe_paths(discovered["opencode"] + [xdg_cfg / "opencode"])
        for home in homes:
            st, detail = remove_opencode_plugin(home, dry_run=dry_run)
            if st in ("removed", "dry-run"):
                print(f"  Removed opencode    -> {detail}" if st == "removed" else f"  [dry-run] Would remove opencode -> {detail}")

    if remove_core:
        app_dir = core.xdg_app_dir()
        if app_dir.exists() or app_dir.is_symlink():
            if not dry_run:
                _remove_path_safe(app_dir)
            print(f"  Removed {app_dir}" if not dry_run else f"  [dry-run] Would remove {app_dir}")
        shim = local_bin_dir() / "warcraft-sound"
        if shim.exists() or shim.is_symlink():
            if not dry_run:
                shim.unlink(missing_ok=True)
            print(f"  Removed {shim}" if not dry_run else f"  [dry-run] Would remove {shim}")

    if restore_t3:
        if not restore_t3_chime(dry_run=dry_run):
            return 1
    elif (t3_userdata_dir() / "client-settings.json.bak").is_file():
        print("  Tip: To re-enable T3 Code's built-in chime, run --restore-t3 or change Settings -> General -> Thread notifications.")

    print("Uninstall complete. Start a new thread/session for changes to take effect.")
    if remove_core:
        print(f"  Note: Kept user config ({core.xdg_config_path()}) and audio cache ({core.xdg_sounds_dir()}); delete manually for a full purge.")
    return 0


def _evaluate_doctor_checks(*, verbose: bool = True) -> tuple[int, dict[str, Any]]:
    """Run read-only diagnostics and return (issue_count, context)."""
    def log(msg: str) -> None:
        if verbose:
            print(msg)

    log(f"Warcraft Research Complete — Doctor ({platform.system()} {platform.machine()})")
    issues = 0

    # 1. Python
    py = core.resolve_python3()
    if core.is_usable_python3(py):
        log(f"  [ok] python3:       {py}")
    else:
        log(f"  [!!] python3:       {py} (Python 3.9+ required)")
        issues += 1

    # 2. Audio backend
    player = core.detect_audio_player()
    if player:
        log(f"  [ok] audio player:  {player}")
        if platform.system() == "Linux" and not core.detect_linux_mp3_player():
            log("  [warn] Linux MP3:   only WAV-only player found; install ffplay, mpv, mpg123, or pw-play for .mp3 clips (ru/pt-br)")
    else:
        log("  [!!] audio player:  NOT FOUND (macOS needs afplay; Linux needs pw-play, paplay, ffplay, or mpv)")
        issues += 1

    # 3. Config
    cfg_path = core.xdg_config_path()
    catalog = core.load_catalog()
    cfg_valid = True
    try:
        cfg = core.read_existing_config_strict(cfg_path)
        mode = str(cfg.get("language") or "babylon")
        pool = cfg.get("babylonLanguages") if isinstance(cfg.get("babylonLanguages"), list) else []
        pool_txt = f" ({','.join(str(x) for x in pool)})" if mode == "babylon" and pool else ""
        enabled_txt = "enabled" if cfg.get("enabled", True) else "MUTED"
        af_txt = ", autoFetch=off" if cfg.get("autoFetch") is False else ""
        qoc_txt = ", quietOnCalls=off" if cfg.get("quietOnCalls") is False else ", quietOnCalls=on"
        log(f"  [ok] config:        {cfg_path} [{enabled_txt}, mode={mode}{pool_txt}, vol={cfg.get('volume')}{qoc_txt}{af_txt}]")
        snooze_rem = core.read_snooze_remaining()
        if snooze_rem > 0:
            mins = max(1, int(round(snooze_rem / 60.0)))
            log(f"  [note] snooze:      active (~{mins}m remaining; run 'warcraft-sound snooze off' to resume)")
    except Exception as exc:
        log(f"  [!!] config:        INVALID JSON at {cfg_path} ({exc})")
        cfg = dict(core.DEFAULT_CONFIG)
        cfg_valid = False
        issues += 1

    # 4. Cached sounds for active language/mode
    dirs = core.sound_search_dirs()
    active_lang = core.normalize_lang(str(cfg.get("language") or "babylon"), catalog) or "babylon"
    active_have = 0
    active_total = 0
    if active_lang == "babylon":
        raw_pool = cfg.get("babylonLanguages") if isinstance(cfg.get("babylonLanguages"), list) else []
        pool_set = {r for x in raw_pool if (r := core.normalize_lang(str(x), catalog, strict=True)) and r != "babylon"}
        include_ready = bool(cfg.get("includeReady", False))
        for lcode, lmeta in catalog.get("languages", {}).items():
            if pool_set and lcode not in pool_set:
                continue
            allow_r = include_ready or (lcode in pool_set and not core.eligible_voices(lmeta, allow_ready=False))
            for vmeta in core.eligible_voices(lmeta, allow_ready=allow_r).values():
                active_total += 1
                if core.find_in_dirs(lcode, vmeta["file"], dirs):
                    active_have += 1
    else:
        lmeta = catalog.get("languages", {}).get(active_lang, {})
        allow_r = bool(cfg.get("includeReady", False)) or not core.eligible_voices(lmeta, allow_ready=False)
        for vmeta in core.eligible_voices(lmeta, allow_ready=allow_r).values():
            active_total += 1
            if core.find_in_dirs(active_lang, vmeta["file"], dirs):
                active_have += 1

    if active_total > 0 and active_have == active_total:
        log(f"  [ok] audio cache:   {active_have}/{active_total} active clips ready ({core.xdg_sounds_dir()})")
    elif active_have > 0:
        log(f"  [warn] audio cache: {active_have}/{active_total} active clips cached (run 'warcraft-sound doctor --fix' to complete)")
    else:
        log(f"  [!!] audio cache:   0/{active_total} active clips downloaded for '{active_lang}'")
        issues += 1

    # 5. XDG app dir & CLI shim
    app_dir = core.xdg_app_dir()
    shim = local_bin_dir() / "warcraft-sound"
    if (app_dir / "scripts" / "play-sound.py").is_file() and (app_dir / "adapters" / "opencode" / f"{PLUGIN_NAME}.js").is_file():
        log(f"  [ok] XDG core app:  {app_dir}")
    else:
        log(f"  [!!] XDG core app:  incomplete or missing at {app_dir} (run ./scripts/install.sh)")
        issues += 1
    on_path = _has_persistent_cli_on_path()
    if shim.is_file():
        path_note = "" if on_path else f" (add {local_bin_dir()} to PATH)"
        log(f"  [ok] CLI shim:      {shim}{path_note}")
    elif on_path:
        log("  [ok] CLI binary:    available on PATH")
    else:
        log(f"  [--] CLI shim:      missing ({shim})")

    # 6. Provider wiring
    t3_info = inspect_t3_settings(include_disabled=False)
    discovered = discover_providers(t3_info)
    hooked: set[str] = set()

    log("\nProviders:")
    if discovered["t3"]:
        t3_ok = all((p / "hooks.json").is_file() for p in discovered["t3"])
        mark = "ok" if t3_ok else "--"
        log(f"  [{mark}] antigravity (T3): {len(discovered['t3'])} profile(s) ({'hooked' if t3_ok else 'not hooked'})")
        if t3_ok:
            hooked.add("t3")
    else:
        log("  [--] antigravity (T3): not detected")

    if discovered["agy"]:
        agy_ok = all((p / "hooks.json").is_file() for p in discovered["agy"])
        mark = "ok" if agy_ok else "--"
        log(f"  [{mark}] antigravity CLI:  {'hooked' if agy_ok else 'not hooked'}")
        if agy_ok:
            hooked.add("agy")
    else:
        log("  [--] antigravity CLI:  not detected")

    if discovered["claude"]:
        statuses = [inspect_json_stop_hook(h / "settings.json") for h in discovered["claude"]]
        if "corrupt" in statuses:
            log(f"  [!!] claude code:      CORRUPT JSON in {', '.join(str(h / 'settings.json') for h in discovered['claude'])}")
            issues += 1
        else:
            c_ok = all(s == "hooked" for s in statuses)
            mark = "ok" if c_ok else "--"
            log(f"  [{mark}] claude code:      {', '.join(str(h / 'settings.json') for h in discovered['claude'])} ({'hooked' if c_ok else 'not hooked'})")
            if c_ok:
                hooked.add("claude")
    else:
        log("  [--] claude code:      not detected")

    if discovered["codex"]:
        statuses = [inspect_json_stop_hook(h / "hooks.json") for h in discovered["codex"]]
        if "corrupt" in statuses:
            log(f"  [!!] codex:            CORRUPT JSON in {', '.join(str(h / 'hooks.json') for h in discovered['codex'])}")
            issues += 1
        else:
            cx_ok = all(s == "hooked" for s in statuses)
            mark = "ok" if cx_ok else "--"
            log(f"  [{mark}] codex:            {', '.join(str(h / 'hooks.json') for h in discovered['codex'])} ({'hooked' if cx_ok else 'not hooked'})")
            if cx_ok:
                hooked.add("codex")
        for h in discovered["codex"]:
            for w in check_codex_config_toml(h):
                log(f"       [warn] {w}")
                issues += 1
        for sh in t3_info.get("codex_shadow_homes") or []:
            sh_hooks = sh / "hooks.json"
            if sh.is_dir() and not sh_hooks.exists() and not sh_hooks.is_symlink():
                log(f"       [note] T3 Codex shadow home {sh} does not have hooks.json linked yet — restart T3 Code.")
    else:
        log("  [--] codex:            not detected")

    if discovered["opencode"]:
        oc_ok = all((h / "plugins" / f"{PLUGIN_NAME}.js").is_file() for h in discovered["opencode"])
        mark = "ok" if oc_ok else "--"
        log(f"  [{mark}] opencode:         {', '.join(str(h / 'plugins') for h in discovered['opencode'])} ({'hooked' if oc_ok else 'not hooked'})")
        if oc_ok:
            hooked.add("opencode")
        log('       [tip] OpenCode v2 built-in sound? Set \'"attention":{"sound":false}\' in ~/.config/opencode/cli.json (restart opencode serve / T3 Code).')
    else:
        log("  [--] opencode:         not detected")

    if discovered.get("cursor"):
        statuses = [inspect_cursor_stop_hook(h / "hooks.json") for h in discovered["cursor"]]
        if "corrupt" in statuses:
            log(f"  [!!] cursor:           CORRUPT JSON in {', '.join(str(h / 'hooks.json') for h in discovered['cursor'])}")
            issues += 1
        else:
            cur_ok = all(s == "hooked" for s in statuses)
            mark = "ok" if cur_ok else "--"
            log(f"  [{mark}] cursor:           {', '.join(str(h / 'hooks.json') for h in discovered['cursor'])} ({'hooked' if cur_ok else 'not hooked'})")
            if cur_ok:
                hooked.add("cursor")
    else:
        log("  [--] cursor:           not detected")

    # 7. T3 coverage summary
    if t3_info.get("error"):
        log(f"\n  [!!] T3 settings.json: INVALID JSON ({t3_info['error']})")
        issues += 1
    else:
        enabled_drivers: set[str] = set(t3_info.get("enabled_drivers") or set())
        if enabled_drivers:
            unhooked = [d for d in sorted(enabled_drivers) if DRIVER_TO_TARGET.get(d) not in hooked]
            if unhooked:
                log(f"\n  [note] T3 enabled providers without hooks: {', '.join(unhooked)} (use 'warcraft-sound sync' or 'warcraft-sound play')")
            else:
                log(f"\n  [ok] T3 coverage: all enabled T3 providers are hooked ({', '.join(sorted(enabled_drivers))})")

    return issues, {
        "py": py,
        "cfg": cfg,
        "cfg_valid": cfg_valid,
        "active_lang": active_lang,
        "active_have": active_have,
        "active_total": active_total,
    }


def run_doctor(*, fix: bool = False) -> int:
    issues, ctx = _evaluate_doctor_checks(verbose=True)
    if not fix:
        return 0 if issues == 0 else 1

    print("\nApplying --fix...")
    # Pick best source root that has adapters/
    app_dir = core.xdg_app_dir()
    if (core.PLUGIN_ROOT / "adapters" / "opencode" / f"{PLUGIN_NAME}.js").is_file():
        src = core.PLUGIN_ROOT
    elif (app_dir / "adapters" / "opencode" / f"{PLUGIN_NAME}.js").is_file():
        src = app_dir
    else:
        src = core.PLUGIN_ROOT

    fetch_rc = 0
    if ctx["active_have"] < ctx["active_total"] and ctx["cfg_valid"]:
        fetch_py = src / "scripts" / "fetch.py"
        if fetch_py.is_file():
            cfg = ctx["cfg"]
            active_lang = ctx["active_lang"]
            cmd = [ctx["py"], str(fetch_py)]
            if active_lang == "babylon":
                raw_pool = cfg.get("babylonLanguages") if isinstance(cfg.get("babylonLanguages"), list) else []
                if raw_pool:
                    cmd.extend(["--include-ready", "--"])
                    cmd.extend(str(x) for x in raw_pool)
                elif cfg.get("includeReady"):
                    cmd.extend(["--include-ready", "--", "all"])
                else:
                    cmd.extend(["--", "babylon"])
            else:
                cmd.extend(["--include-ready", "--", active_lang])
            fetch_rc = subprocess.run(cmd, check=False).returncode

    sync_rc = run_install_or_sync(
        src,
        selected=set(ALL_TARGETS),
        explicit=set(),
        configure_audio=False,
        quiet=True,
    )
    remaining, _ = _evaluate_doctor_checks(verbose=False)
    return 0 if (fetch_rc == 0 and sync_rc == 0 and remaining == 0) else 1


def usage(prog: str = "install.sh") -> str:
    return f"""Usage: {prog} [options]

Default behavior:
  Installs the provider-neutral core to ~/.local/share/warcraft-research-complete/app,
  links ~/.local/bin/warcraft-sound, downloads Babylon Mode (7 authentic WC3 completion
  languages, preserving existing config.json if already configured), and auto-wires:
    • T3 Code Antigravity profiles & Antigravity CLI
    • Claude Code (~/.claude/settings.json + custom T3 homePath)
    • Codex (~/.codex/hooks.json + custom T3 homePath — zero config.toml edits)
    • OpenCode v1 & v2 (~/.config/opencode/plugins/warcraft-research-complete.js)
    • Cursor (~/.cursor/hooks.json — version 1 flat stop hook)

Options:
  --only <csv>          Only wire listed providers (t3,agy,antigravity,claude,codex,opencode,cursor)
  --skip <csv>          Skip listed providers (e.g. --skip agy)
  --t3 / --agy / --claude / --codex / --opencode / --cursor
                        Explicitly select specific provider(s)
  --no-t3               Exclude T3 Antigravity profiles
  --cli-only            Install core + `warcraft-sound play` CLI only (no hooks)
  --workspace <dir>     Install Antigravity plugin into <dir>/.agents/plugins/ only
  --babylon             Explicitly enable Babylon Mode (default on fresh install)
  --langs <codes>       Lowkey option: subset (e.g. en,ru,zh-cn) or 1 language (e.g. ru)
  --lang <code>         Lowkey option: lock to a single language (or 'all' / 'babylon')
  --faction <name>      Voice: human|orc|undead|nightelf|naga|peon|peasant|acolyte|random
  --skip-fetch          Skip audio downloads and set autoFetch=false (alias: --offline)
  --mute-t3             Mute T3 built-in chime (only if all enabled T3 providers are hooked)
  --mute-t3=force       Mute T3 built-in chime even when unhooked T3 providers are enabled
  --restore-t3          Restore T3 notificationMode from client-settings.json.bak
  --uninstall           Remove hooks, plugin files, core app, and CLI shim
  --dry-run             Preview every action without modifying files
  --quiet               Skip celebratory test sound at the end
  -h, --help            Show this help"""


def uninstall_usage() -> str:
    return """Usage: warcraft-sound uninstall [options]

Options:
  --only <csv>          Remove only listed providers (keeps core app & other providers)
  --skip <csv>          Keep listed providers (keeps core app)
  --workspace <dir>     Remove workspace install at <dir>/.agents/plugins/warcraft-research-complete
  --restore-t3          Restore T3 Code notificationMode from client-settings.json.bak
  --dry-run             Preview removals without modifying files
  -h, --help            Show this help"""


def _require_value(args: list[str], idx: int, flag: str) -> str:
    if idx + 1 >= len(args) or not args[idx + 1].strip():
        raise ValueError(f"Missing value for {flag}")
    return args[idx + 1]


def main(argv: list[str] | None = None, *, uninstall_mode: bool = False, prog: str = "install.sh") -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    explicit_flags: set[str] = set()
    only_targets: set[str] = set()
    skip_targets: set[str] = set()
    cli_only = False
    workspace_dir = ""
    mute_mode = ""
    restore_t3 = False
    uninstall = uninstall_mode
    quiet = False
    dry_run = False
    skip_fetch = False
    explicit_lang = False
    explicit_audio = False
    lang_arg = "babylon"
    langs_arg = ""
    faction = ""

    i = 0
    try:
        while i < len(args):
            tok = args[i]
            if tok in ("-h", "--help"):
                print(uninstall_usage() if uninstall else usage(prog))
                return 0
            if tok == "--t3":
                explicit_flags.add("t3")
                i += 1
            elif tok == "--agy":
                explicit_flags.add("agy")
                i += 1
            elif tok == "--antigravity":
                explicit_flags.update(("t3", "agy"))
                i += 1
            elif tok in ("--claude", "--claude-code"):
                explicit_flags.add("claude")
                i += 1
            elif tok == "--codex":
                explicit_flags.add("codex")
                i += 1
            elif tok == "--opencode":
                explicit_flags.add("opencode")
                i += 1
            elif tok in ("--cursor", "--cursor-agent"):
                explicit_flags.add("cursor")
                i += 1
            elif tok == "--no-t3":
                skip_targets.add("t3")
                i += 1
            elif tok == "--cli-only":
                cli_only = True
                i += 1
            elif tok == "--only":
                only_targets |= _parse_target_csv(_require_value(args, i, "--only"))
                i += 2
            elif tok.startswith("--only="):
                only_targets |= _parse_target_csv(tok.split("=", 1)[1])
                i += 1
            elif tok == "--skip":
                skip_targets |= _parse_target_csv(_require_value(args, i, "--skip"))
                i += 2
            elif tok.startswith("--skip="):
                skip_targets |= _parse_target_csv(tok.split("=", 1)[1])
                i += 1
            elif tok == "--workspace":
                workspace_dir = _require_value(args, i, "--workspace")
                i += 2
            elif tok.startswith("--workspace="):
                val = tok.split("=", 1)[1].strip()
                if not val:
                    raise ValueError("Missing value for --workspace")
                workspace_dir = val
                i += 1
            elif tok in ("--babylon", "--babel", "--вавилон"):
                lang_arg = "babylon"
                langs_arg = ""
                explicit_lang = True
                explicit_audio = True
                i += 1
            elif tok == "--langs":
                langs_arg = _require_value(args, i, "--langs")
                explicit_lang = True
                explicit_audio = True
                i += 2
            elif tok.startswith("--langs="):
                val = tok.split("=", 1)[1].strip()
                if not val:
                    raise ValueError("Missing value for --langs")
                langs_arg = val
                explicit_lang = True
                explicit_audio = True
                i += 1
            elif tok in ("--lang", "--language"):
                lang_arg = _require_value(args, i, tok)
                langs_arg = ""
                explicit_lang = True
                explicit_audio = True
                i += 2
            elif tok.startswith("--lang=") or tok.startswith("--language="):
                val = tok.split("=", 1)[1].strip()
                if not val:
                    raise ValueError(f"Missing value for {tok.split('=', 1)[0]}")
                lang_arg = val
                langs_arg = ""
                explicit_lang = True
                explicit_audio = True
                i += 1
            elif tok in ("--faction", "--voice"):
                faction = _require_value(args, i, tok)
                explicit_audio = True
                i += 2
            elif tok.startswith("--faction=") or tok.startswith("--voice="):
                val = tok.split("=", 1)[1].strip()
                if not val:
                    raise ValueError(f"Missing value for {tok.split('=', 1)[0]}")
                faction = val
                explicit_audio = True
                i += 1
            elif tok in ("--skip-fetch", "--offline"):
                skip_fetch = True
                i += 1
            elif tok == "--mute-t3":
                mute_mode = "safe"
                i += 1
            elif tok == "--mute-t3=force":
                mute_mode = "force"
                i += 1
            elif tok == "--restore-t3":
                restore_t3 = True
                i += 1
            elif tok == "--uninstall":
                uninstall = True
                i += 1
            elif tok == "--dry-run":
                dry_run = True
                i += 1
            elif tok == "--quiet":
                quiet = True
                i += 1
            else:
                raise ValueError(f"Unknown option: {tok}")

        if not uninstall and not (restore_t3 and not explicit_audio):
            _validate_audio_options(lang_arg, langs_arg, faction)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        print(uninstall_usage() if uninstall else usage(prog), file=sys.stderr)
        return 1

    if restore_t3 and not uninstall:
        return 0 if restore_t3_chime(dry_run=dry_run) else 1

    selected, explicit = _resolve_requested_targets(explicit_flags, only_targets, skip_targets, cli_only)

    if uninstall:
        if cli_only:
            return run_uninstall(
                selected=set(),
                remove_core=True,
                workspace_dir="",
                restore_t3=restore_t3,
                dry_run=dry_run,
            )
        remove_core = not (explicit_flags or only_targets or skip_targets) and not workspace_dir
        return run_uninstall(
            selected=selected if (explicit_flags or only_targets) else set(ALL_TARGETS) - skip_targets,
            remove_core=remove_core,
            workspace_dir=workspace_dir,
            restore_t3=restore_t3,
            dry_run=dry_run,
        )

    return run_install_or_sync(
        core.PLUGIN_ROOT,
        selected=selected,
        explicit=explicit,
        workspace_dir=workspace_dir,
        mute_mode=mute_mode,
        quiet=quiet,
        dry_run=dry_run,
        configure_audio=True,
        explicit_lang=explicit_lang,
        explicit_audio=explicit_audio,
        skip_fetch=skip_fetch,
        explicit_offline=skip_fetch,
        lang_arg=lang_arg,
        langs_arg=langs_arg,
        faction=faction,
    )


if __name__ == "__main__":
    raise SystemExit(main())
