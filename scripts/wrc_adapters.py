#!/usr/bin/env python3
"""Provider adapter normalization & hook runner for warcraft-research-complete."""

from __future__ import annotations

import json
import platform
import select
import sys
from typing import Any

import wrc_core as core

ALLOWED_TERMINATION_REASONS = {
    "",
    "NO_TOOL_CALL",
    "TERMINAL_STEP_TYPE",
    "INJECTED_RESPONSE",
}

MAX_STDIN_BYTES = 2 * 1024 * 1024  # 2 MiB guard against unbounded hook payloads

SOURCE_ALIASES = {
    "agy": "antigravity",
    "t3": "antigravity",
    "t3-antigravity": "antigravity",
    "antigravity": "antigravity",
    "claude": "claude",
    "claude-code": "claude",
    "claudeagent": "claude",
    "codex": "codex",
    "opencode": "opencode",
    "cursor": "cursor",
    "cursor-agent": "cursor",
    "cli": "cli",
    "shell": "cli",
    "generic": "cli",
    "manual": "cli",
}


def normalize_source(raw: str | None) -> str | None:
    if not raw or not raw.strip():
        return None
    return SOURCE_ALIASES.get(raw.strip().lower())


def resolve_explicit_source(raw: str | None) -> str | None:
    """Resolve an explicitly provided --source value; unknown non-empty names map to 'cli' (never 'antigravity')."""
    if not raw or not raw.strip():
        return None
    return normalize_source(raw) or "cli"


def infer_source(payload: dict[str, Any], explicit_source: str | None = None) -> str:
    if explicit_source and explicit_source.strip():
        return resolve_explicit_source(explicit_source) or "cli"
    if any(k in payload for k in ("terminationReason", "rootConversationId", "conversationId", "fullyIdle", "workspacePaths")):
        return "antigravity"
    if payload.get("hook_event_name") == "stop" or "generation_id" in payload:
        return "cursor"
    if "hook_event_name" in payload:
        if "turn_id" in payload:
            return "codex"
        return "claude"
    if payload.get("type") == "agent-turn-complete":
        return "codex"
    return "antigravity"


def is_t3_internal_text_gen(payload: dict[str, Any]) -> bool:
    cwd = str(payload.get("cwd") or "")
    if "t3-antigravity-text-" in cwd:
        return True
    for key in ("workspacePaths", "workspace_roots"):
        ws_paths = payload.get(key)
        if isinstance(ws_paths, list):
            for ws in ws_paths:
                if "t3-antigravity-text-" in str(ws):
                    return True
    return False


def should_play_for_source(
    source: str,
    payload: dict[str, Any],
    cfg: dict[str, Any],
    *,
    is_subagent: bool = False,
) -> bool:
    if not cfg.get("enabled", True):
        return False

    if is_subagent and not cfg.get("notifySubagents", False):
        return False

    if source == "antigravity":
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

    if source in ("claude", "codex"):
        if is_t3_internal_text_gen(payload):
            return False

        if payload.get("stop_hook_active") is True:
            return False

        event_name = str(payload.get("hook_event_name") or "")
        if event_name == "SubagentStop" and not cfg.get("notifySubagents", False):
            return False
        if event_name and event_name not in ("Stop", "SubagentStop"):
            return False
        if not cfg.get("notifySubagents", False) and payload.get("agent_id"):
            return False
        return True

    if source == "opencode":
        title = str(payload.get("title") or "")
        if title.startswith("T3 Code "):
            return False
        if not cfg.get("notifySubagents", False) and payload.get("parentID"):
            return False
        return True

    if source == "cursor":
        if is_t3_internal_text_gen(payload):
            return False
        event_name = str(payload.get("hook_event_name") or "").lower()
        if event_name and event_name != "stop":
            return False
        status = str(payload.get("status") or "").lower()
        if status in ("aborted", "error", "cancelled", "canceled"):
            return False
        return True

    return True


def should_consider_playing(payload: dict[str, Any], cfg: dict[str, Any]) -> bool:
    """Backward-compatible Antigravity guard helper used by v1.3 tests."""
    return should_play_for_source("antigravity", payload, cfg)


def format_hook_stdout(source: str) -> str:
    """Antigravity requires {"decision": "allow"}; Cursor expects valid JSON {}; Claude/Codex/OpenCode/CLI expect empty stdout."""
    if source == "antigravity":
        return '{"decision": "allow"}\n'
    if source == "cursor":
        return "{}\n"
    return ""


def _read_bounded_stdin(timeout_sec: float = 0.5) -> tuple[bool, dict[str, Any]]:
    """Read up to MAX_STDIN_BYTES from stdin without hanging forever. Returns (valid, payload_dict)."""
    if sys.stdin is None:
        return True, {}
    try:
        if sys.stdin.isatty():
            return True, {}
    except Exception:
        return True, {}

    if platform.system() != "Windows":
        try:
            fd = sys.stdin.fileno()
            ready, _, _ = select.select([fd], [], [], timeout_sec)
            if not ready:
                core.debug_log("stdin not readable within timeout; treating as empty payload")
                return True, {}
        except (OSError, ValueError):
            pass

    try:
        buf = getattr(sys.stdin, "buffer", None)
        if buf is not None:
            raw_bytes = buf.read(MAX_STDIN_BYTES + 1)
            if len(raw_bytes) > MAX_STDIN_BYTES:
                core.debug_log("stdin payload exceeded 2 MiB cap; skipping")
                return False, {}
            raw = raw_bytes.decode("utf-8", errors="replace")
        else:
            raw = sys.stdin.read(MAX_STDIN_BYTES + 1)
            if len(raw) > MAX_STDIN_BYTES:
                core.debug_log("stdin payload exceeded 2 MiB cap; skipping")
                return False, {}
    except Exception as exc:
        core.debug_log(f"stdin read failed: {exc}")
        return False, {}

    if not raw.strip():
        return True, {}
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        core.debug_log("stdin JSON was not an object; skipping playback")
        return False, {}
    return True, parsed


def handle_hook(
    explicit_source: str | None = None,
    *,
    is_subagent: bool = False,
    read_stdin: bool = True,
    lang_override: str | None = None,
    faction_override: str | None = None,
) -> int:
    resolved_source = resolve_explicit_source(explicit_source) if (explicit_source and explicit_source.strip()) else "antigravity"
    try:
        payload: dict[str, Any] = {}
        if read_stdin:
            ok, payload = _read_bounded_stdin(timeout_sec=0.5)
            if not ok:
                return 0

        resolved_source = infer_source(payload, explicit_source)
        catalog = core.load_catalog()
        cfg = core.load_config(catalog)

        if should_play_for_source(resolved_source, payload, cfg, is_subagent=is_subagent):
            core.execute_play(
                cfg,
                catalog,
                lang_override=lang_override,
                faction_override=faction_override,
                respect_cooldown=True,
                respect_enabled=True,
                source=resolved_source,
            )
    except Exception as exc:
        core.debug_log(f"[{resolved_source}] Hook error (failing open): {exc}")
    finally:
        out = format_hook_stdout(resolved_source)
        if out:
            sys.stdout.write(out)
            sys.stdout.flush()

    return 0
