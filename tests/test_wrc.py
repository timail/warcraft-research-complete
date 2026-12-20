#!/usr/bin/env python3
"""Zero-dependency unit & integration test suite for warcraft-research-complete v2.0."""

from __future__ import annotations

import hashlib
import http.server
import importlib.util
import json
import os
import re
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
ADAPTERS_DIR = REPO_ROOT / "adapters"
CATALOG_PATH = SCRIPTS_DIR / "catalog.json"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


PS = load_module("play_sound", SCRIPTS_DIR / "play-sound.py")
FETCH = load_module("fetch_mod", SCRIPTS_DIR / "fetch.py")
ADAPTERS = load_module("wrc_adapters_mod", SCRIPTS_DIR / "wrc_adapters.py")
INSTALLER = load_module("wrc_install_mod", SCRIPTS_DIR / "wrc_install.py")


class TestCatalogIntegrity(unittest.TestCase):
    def setUp(self) -> None:
        self.catalog = PS.load_catalog()

    def test_schema_and_immutable_commit_sha_urls(self) -> None:
        self.assertEqual(self.catalog["version"], 3)
        sha_re = re.compile(r"^[0-9a-f]{64}$")
        commit_url_re = re.compile(r"^https://raw\.githubusercontent\.com/[^/]+/[^/]+/[0-9a-f]{40}/")

        complete_langs = 0
        complete_clips = 0
        ready_clips = 0

        for lcode, lmeta in self.catalog["languages"].items():
            self.assertIn(lmeta["defaultFaction"], lmeta["voices"], f"{lcode} defaultFaction missing")
            has_complete = False
            for vkey, vmeta in lmeta["voices"].items():
                self.assertRegex(vmeta["sha256"], sha_re, f"Invalid sha256 on {lcode}/{vkey}")
                self.assertRegex(
                    vmeta["url"],
                    commit_url_re,
                    f"URL must be pinned to 40-char commit SHA (not mutable branch): {lcode}/{vkey}",
                )
                self.assertIn(vmeta["event"], ("complete", "ready"))
                self.assertIn(vmeta["tier"], ("research", "work", "ready"))
                self.assertTrue(vmeta.get("quote"))
                self.assertTrue(vmeta.get("translation"))
                if vmeta["event"] == "complete":
                    has_complete = True
                    complete_clips += 1
                else:
                    ready_clips += 1
            if has_complete:
                complete_langs += 1

        self.assertEqual(complete_langs, 7)
        self.assertEqual(complete_clips, 30)
        self.assertEqual(ready_clips, 7)

    def test_aliases_resolve_to_valid_languages(self) -> None:
        for alias, target in self.catalog["aliases"].items():
            self.assertIn(target, self.catalog["languages"], f"Broken alias {alias} -> {target}")

    def test_readme_doc_sync(self) -> None:
        for readme in (REPO_ROOT / "README.md", REPO_ROOT / "docs" / "README.ru.md", REPO_ROOT / "docs" / "README.zh-cn.md"):
            text = readme.read_text(encoding="utf-8")
            for lcode in ("en", "ru", "zh-cn", "de", "fr", "cs", "pt-br"):
                self.assertIn(f"`{lcode}`", text, f"{readme.name} missing language `{lcode}`")
            self.assertIn("./scripts/install.sh", text, f"{readme.name} missing ./scripts/install.sh")

    def test_plugin_and_hooks_json_valid(self) -> None:
        plugin = json.loads((REPO_ROOT / "plugin.json").read_text(encoding="utf-8"))
        hooks = json.loads((REPO_ROOT / "hooks.json").read_text(encoding="utf-8"))
        pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        pkg_init = (REPO_ROOT / "src" / "warcraft_sound" / "__init__.py").read_text(encoding="utf-8")
        self.assertEqual(plugin["name"], "warcraft-research-complete")
        self.assertEqual(plugin["version"], "2.2.0")
        self.assertIn('version = "2.2.0"', pyproject)
        self.assertIn('__version__ = "2.2.0"', pkg_init)
        self.assertIn("Stop", hooks["warcraft-research-complete"])

    def test_soundboard_security_csp_sri_and_viral_features(self) -> None:
        html = (REPO_ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        self.assertIn('http-equiv="Content-Security-Policy"', html)
        self.assertIn("connect-src 'self' https://raw.githubusercontent.com", html)
        self.assertNotIn("innerHTML", html)
        self.assertIsNone(re.search(r"\son[a-z]+\s*=", html, re.IGNORECASE), "Inline event handler found in Soundboard HTML")
        self.assertIn("opts.integrity = sri", html)
        self.assertIn("createDynamicsCompressor", html)
        self.assertIn("fireSwarm", html)
        self.assertIn("enterQuiz", html)
        self.assertIn("BOUNTIES", html)

    def test_workflows_pinned_to_40_char_shas(self) -> None:
        wf_dir = REPO_ROOT / ".github" / "workflows"
        uses_re = re.compile(r"^\s*-?\s*uses:\s*([^\s#]+)", re.MULTILINE)
        pinned_re = re.compile(r"^[^@]+@[0-9a-f]{40}$")
        for wf in sorted(wf_dir.glob("*.yml")):
            text = wf.read_text(encoding="utf-8")
            uses = uses_re.findall(text)
            self.assertTrue(uses, f"No uses: found in {wf.name}")
            for ref in uses:
                self.assertRegex(ref, pinned_re, f"Unpinned Action in {wf.name}: {ref}")
            self.assertIn("persist-credentials: false", text, f"Missing persist-credentials: false in {wf.name}")


class TestBabylonAndHookLogic(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.sounds = self.root / "sounds"
        self.state = self.root / "state"
        self.catalog = PS.load_catalog()
        for lcode, lmeta in self.catalog["languages"].items():
            ldir = self.sounds / lcode
            ldir.mkdir(parents=True, exist_ok=True)
            for vmeta in lmeta["voices"].values():
                (ldir / vmeta["file"]).write_bytes(b"RIFF0000WAVEfmt ")

        self.env_patch = mock.patch.dict(
            os.environ,
            {
                "XDG_DATA_HOME": str(self.root / "xdg_data"),
                "WARCRAFT_NOTIFY_STATE_DIR": str(self.state),
            },
        )
        self.env_patch.start()
        target = self.root / "xdg_data" / "warcraft-research-complete"
        target.mkdir(parents=True, exist_ok=True)
        self.sounds.rename(target / "sounds")

    def tearDown(self) -> None:
        self.env_patch.stop()
        self.tmp.cleanup()

    def test_babylon_is_default_and_honest_completion_only(self) -> None:
        self.assertEqual(PS.DEFAULT_CONFIG["language"], "babylon")
        self.assertEqual(PS.DEFAULT_CONFIG["faction"], "random")

        cfg = dict(PS.DEFAULT_CONFIG)
        prev = ""
        counts: Counter[str] = Counter()
        for _ in range(280):
            p, lcode, vkey, _, _ = PS.find_sound_file(cfg, self.catalog, last_lang=prev)
            self.assertIsNotNone(p)
            self.assertNotEqual(lcode, prev, "Babylon must not repeat consecutive languages")
            self.assertEqual(
                self.catalog["languages"][lcode]["voices"][vkey]["event"],
                "complete",
                f"Leaked non-completion clip {lcode}/{vkey} into default Babylon Mode",
            )
            prev = lcode
            counts[lcode] += 1

        self.assertEqual(set(counts.keys()), {"en", "ru", "zh-cn", "de", "fr", "cs", "pt-br"})
        for lc, cnt in counts.items():
            self.assertGreaterEqual(cnt, 18, f"Language {lc} under-sampled: {counts}")

    def test_babylon_subset_and_explicit_ready_language(self) -> None:
        cfg = dict(PS.DEFAULT_CONFIG, babylonLanguages=["ru", "zh-cn", "de"])
        prev = ""
        seen = set()
        for _ in range(30):
            _, lcode, _, _, _ = PS.find_sound_file(cfg, self.catalog, last_lang=prev)
            self.assertIn(lcode, {"ru", "zh-cn", "de"})
            self.assertNotEqual(lcode, prev)
            prev = lcode
            seen.add(lcode)
        self.assertEqual(seen, {"ru", "zh-cn", "de"})

        p, lcode, vkey, _, _ = PS.find_sound_file(cfg, self.catalog, lang_override="ko")
        self.assertIsNotNone(p)
        self.assertEqual(lcode, "ko")
        self.assertIn(vkey, ("human", "orc"))

    def test_should_consider_playing_guards(self) -> None:
        cfg = dict(PS.DEFAULT_CONFIG)
        base = {
            "terminationReason": "NO_TOOL_CALL",
            "fullyIdle": True,
            "cwd": "/Users/dev/project",
            "conversationId": "c1",
            "rootConversationId": "c1",
        }
        self.assertTrue(PS.should_consider_playing(base, cfg))
        self.assertFalse(PS.should_consider_playing({**base, "cwd": "/tmp/t3-antigravity-text-abc"}, cfg))
        self.assertFalse(PS.should_consider_playing({**base, "conversationId": "child-1"}, cfg))
        self.assertFalse(PS.should_consider_playing({**base, "terminationReason": "USER_CANCELED"}, cfg))
        self.assertFalse(PS.should_consider_playing({**base, "fullyIdle": False}, cfg))
        self.assertFalse(PS.should_consider_playing(base, {**cfg, "enabled": False}))

    def test_provider_adapter_contracts_and_stdout(self) -> None:
        cfg = dict(PS.DEFAULT_CONFIG)

        # Claude Code Stop payload & loop guard
        claude_stop = {"hook_event_name": "Stop", "stop_hook_active": False, "session_id": "s1", "cwd": "/repo"}
        self.assertEqual(ADAPTERS.infer_source(claude_stop), "claude")
        self.assertTrue(ADAPTERS.should_play_for_source("claude", claude_stop, cfg))
        self.assertFalse(ADAPTERS.should_play_for_source("claude", {**claude_stop, "stop_hook_active": True}, cfg))
        self.assertFalse(ADAPTERS.should_play_for_source("claude", {**claude_stop, "hook_event_name": "SubagentStop"}, cfg))
        self.assertTrue(
            ADAPTERS.should_play_for_source("claude", {**claude_stop, "hook_event_name": "SubagentStop"}, {**cfg, "notifySubagents": True})
        )
        self.assertFalse(ADAPTERS.should_play_for_source("claude", {**claude_stop, "agent_id": "sub-1"}, cfg))

        # Codex Stop payload & loop guard
        codex_stop = {
            "hook_event_name": "Stop",
            "turn_id": "t1",
            "session_id": "s1",
            "stop_hook_active": False,
            "cwd": "/repo",
        }
        self.assertEqual(ADAPTERS.infer_source(codex_stop), "codex")
        self.assertTrue(ADAPTERS.should_play_for_source("codex", codex_stop, cfg))
        self.assertFalse(ADAPTERS.should_play_for_source("codex", {**codex_stop, "stop_hook_active": True}, cfg))

        # OpenCode subagent & T3 internal title filtering
        self.assertTrue(ADAPTERS.should_play_for_source("opencode", {}, cfg))
        self.assertFalse(ADAPTERS.should_play_for_source("opencode", {}, cfg, is_subagent=True))
        self.assertTrue(ADAPTERS.should_play_for_source("opencode", {}, {**cfg, "notifySubagents": True}, is_subagent=True))
        self.assertFalse(ADAPTERS.should_play_for_source("opencode", {"title": "T3 Code generateThreadTitle"}, cfg))

        # Cursor first-class Stop payload, aborted/error filtering & valid JSON {} stdout
        cursor_stop = {"hook_event_name": "stop", "generation_id": "g1", "status": "completed"}
        self.assertEqual(ADAPTERS.infer_source(cursor_stop), "cursor")
        self.assertEqual(ADAPTERS.infer_source({}, "cursor"), "cursor")
        self.assertTrue(ADAPTERS.should_play_for_source("cursor", cursor_stop, cfg))
        self.assertFalse(ADAPTERS.should_play_for_source("cursor", {**cursor_stop, "status": "aborted"}, cfg))
        self.assertFalse(ADAPTERS.should_play_for_source("cursor", {**cursor_stop, "status": "error"}, cfg))
        self.assertEqual(ADAPTERS.format_hook_stdout("cursor"), "{}\n")

        # Unknown --source (e.g. pi, shell) MUST map to 'cli' and emit empty stdout (never antigravity allow JSON!)
        self.assertEqual(ADAPTERS.infer_source({}, "pi"), "cli")
        self.assertEqual(ADAPTERS.infer_source({}, "shell"), "cli")
        self.assertEqual(ADAPTERS.format_hook_stdout("cli"), "")

        # Claude/Codex must also skip T3 internal antigravity text-gen cwd
        self.assertFalse(
            ADAPTERS.should_play_for_source("claude", {**claude_stop, "cwd": "/tmp/t3-antigravity-text-xyz"}, cfg)
        )

        # Host-exact stdout contracts: Antigravity prints {"decision":"allow"}, Cursor prints {}, all others print empty stdout
        self.assertEqual(ADAPTERS.format_hook_stdout("antigravity"), '{"decision": "allow"}\n')
        self.assertEqual(ADAPTERS.format_hook_stdout("cursor"), "{}\n")
        for src in ("claude", "codex", "opencode", "cli"):
            self.assertEqual(ADAPTERS.format_hook_stdout(src), "")

    def test_hook_subprocess_stdout_contracts_fail_open(self) -> None:
        env = {
            **os.environ,
            "WARCRAFT_NOTIFY_CONFIG": str(self.root / "cfg.json"),
            "WARCRAFT_NOTIFY_STATE_DIR": str(self.state),
            "XDG_DATA_HOME": str(self.root / "xdg_data"),
        }
        (self.root / "cfg.json").write_text(json.dumps({"enabled": False}), encoding="utf-8")

        # Antigravity must output {"decision": "allow"} even on corrupt stdin
        res_agy = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "play-sound.py")],
            input="{broken json",
            text=True,
            capture_output=True,
            env=env,
        )
        self.assertEqual(res_agy.returncode, 0)
        self.assertEqual(json.loads(res_agy.stdout), {"decision": "allow"})

        # Claude, Codex & unknown CLI sources (--source pi/shell) must exit 0 with empty stdout (also verify -S -B)
        for src in ("claude", "codex", "pi", "shell"):
            res = subprocess.run(
                [sys.executable, "-S", "-B", str(SCRIPTS_DIR / "play-sound.py"), "--source", src, "--wrc-managed"],
                input=json.dumps({"hook_event_name": "Stop", "stop_hook_active": False}),
                text=True,
                capture_output=True,
                env=env,
            )
            self.assertEqual(res.returncode, 0)
            self.assertEqual(res.stdout, "", f"{src} hook must emit empty stdout, got: {res.stdout!r}")

        # Cursor must exit 0 with valid JSON {} stdout
        res_cur = subprocess.run(
            [sys.executable, "-S", "-B", str(SCRIPTS_DIR / "play-sound.py"), "--source", "cursor", "--wrc-managed"],
            input=json.dumps({"hook_event_name": "stop", "status": "completed"}),
            text=True,
            capture_output=True,
            env=env,
        )
        self.assertEqual(res_cur.returncode, 0)
        self.assertEqual(json.loads(res_cur.stdout), {})

        # Non-dict JSON stdin ([], null) must not crash or trigger playback
        res_arr = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "play-sound.py"), "--source", "claude"],
            input="[]",
            text=True,
            capture_output=True,
            env=env,
        )
        self.assertEqual(res_arr.returncode, 0)
        self.assertEqual(res_arr.stdout, "")

    def test_concurrent_hooks_respect_state_lock_cooldown(self) -> None:
        cfg = dict(PS.DEFAULT_CONFIG, cooldownSec=5.0)
        played: list[str] = []
        played_lock = threading.Lock()

        def fake_play(path: Path, vol: float) -> bool:
            with played_lock:
                played.append(path.name)
            return True

        def worker() -> None:
            with PS.state_lock() as sdir:
                st = PS.read_state(sdir)
                import time

                now = time.time()
                if now - PS.safe_float(st.get("last_played"), 0.0, 0.0, 1e18) < cfg["cooldownSec"]:
                    return
                p, lc, _, _, _ = PS.find_sound_file(cfg, self.catalog, last_lang=str(st.get("last_lang") or ""))
                if p and fake_play(p, 0.5):
                    st["last_played"] = round(now, 3)
                    st["last_lang"] = lc
                    PS.write_state(sdir, st)

        threads = [threading.Thread(target=worker) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(played), 1, f"Expected exactly 1 concurrent trigger, got {len(played)}")

    def test_linux_env_sanitization(self) -> None:
        with mock.patch.dict(
            os.environ,
            {
                "LC_ALL": "de_DE.UTF-8",
                "LD_LIBRARY_PATH": "/tmp/.mount_T3CodeXYZ/usr/lib:/usr/local/lib:/opt/t3code/lib",
            },
        ):
            env = PS.sanitized_linux_env()
            self.assertEqual(env["LC_ALL"], "C")
            self.assertEqual(env["LD_LIBRARY_PATH"], "/usr/local/lib")


class TestMultiProviderInstallerAndCLI(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.home = self.root / "home"
        self.home.mkdir(parents=True, exist_ok=True)
        self.cfg = self.root / "config.json"
        self.xdg_data = self.root / "data"
        self.xdg_cfg = self.root / "xdg_cfg"
        self.bin_dir = self.root / "bin"
        self.t3_home = self.root / "t3"

        self.env = {
            **os.environ,
            "HOME": str(self.home),
            "WARCRAFT_NOTIFY_CONFIG": str(self.cfg),
            "WARCRAFT_NOTIFY_STATE_DIR": str(self.root / "state"),
            "WARCRAFT_NOTIFY_BIN_DIR": str(self.bin_dir),
            "XDG_DATA_HOME": str(self.xdg_data),
            "XDG_CONFIG_HOME": str(self.xdg_cfg),
            "T3CODE_HOME": str(self.t3_home),
        }
        # Strip host env overrides so tests stay 100% isolated
        for k in ("CLAUDE_CONFIG_DIR", "CODEX_HOME", "OPENCODE_CONFIG_DIR", "WARCRAFT_NOTIFY_APP_DIR"):
            self.env.pop(k, None)

        # Pre-seed synthetic audio clips so installer tests never need network
        cat = PS.load_catalog()
        for lcode, lmeta in cat["languages"].items():
            ldir = self.xdg_data / "warcraft-research-complete" / "sounds" / lcode
            ldir.mkdir(parents=True, exist_ok=True)
            for vmeta in lmeta["voices"].values():
                (ldir / vmeta["file"]).write_bytes(b"RIFF0000WAVEfmt ")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_configure_rejects_nan_and_preserves_corrupt_config(self) -> None:
        for bad in ("nan", "inf", "-0.1", "1.5"):
            res = subprocess.run(
                [str(SCRIPTS_DIR / "configure.sh"), "volume", bad],
                env=self.env,
                text=True,
                capture_output=True,
            )
            self.assertNotEqual(res.returncode, 0, f"Should reject volume {bad}")

        self.cfg.write_text("{corrupt json", encoding="utf-8")
        res = subprocess.run(
            [str(SCRIPTS_DIR / "configure.sh"), "volume", "0.5"],
            env=self.env,
            text=True,
            capture_output=True,
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertEqual(self.cfg.read_text(encoding="utf-8"), "{corrupt json")

    def test_json_stop_hook_zero_clobber_roundtrip_and_codex_strict_schema(self) -> None:
        settings = self.root / "claude_settings.json"
        existing = {
            "theme": "dark",
            "hooks": {
                "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "echo pre"}]}],
                "Stop": [{"hooks": [{"type": "command", "command": "echo existing-user-hook"}]}],
            },
        }
        settings.write_text(json.dumps(existing, indent=2), encoding="utf-8")
        cmd = "/opt/homebrew/bin/python3 /tmp/app/scripts/play-sound.py --source claude --wrc-managed"

        # Install twice -> must be strictly idempotent and preserve sibling hooks
        st1, _ = INSTALLER.upsert_json_stop_hook(settings, cmd)
        st2, _ = INSTALLER.upsert_json_stop_hook(settings, cmd)
        self.assertEqual(st1, "installed")
        self.assertEqual(st2, "installed")

        after = json.loads(settings.read_text(encoding="utf-8"))
        self.assertEqual(after["theme"], "dark")
        self.assertIn("PreToolUse", after["hooks"])
        stop_cmds = [h["command"] for g in after["hooks"]["Stop"] for h in g["hooks"]]
        self.assertEqual(stop_cmds.count("echo existing-user-hook"), 1)
        self.assertEqual(stop_cmds.count(cmd), 1)
        self.assertTrue(Path(f"{settings}.wrc.bak").is_file())

        # Uninstall -> restores exact sibling hooks and leaves theme intact
        rm_st, _ = INSTALLER.remove_json_stop_hook(settings, delete_if_empty=False)
        self.assertEqual(rm_st, "removed")
        final = json.loads(settings.read_text(encoding="utf-8"))
        self.assertEqual(final["theme"], "dark")
        final_cmds = [h["command"] for g in final["hooks"]["Stop"] for h in g["hooks"]]
        self.assertEqual(final_cmds, ["echo existing-user-hook"])

        # Codex hooks.json strict schema: ONLY "hooks" top-level key (Serde deny_unknown_fields)
        codex_hooks = self.root / "codex_hooks.json"
        INSTALLER.upsert_json_stop_hook(codex_hooks, cmd.replace("claude", "codex"))
        codex_doc = json.loads(codex_hooks.read_text(encoding="utf-8"))
        self.assertEqual(set(codex_doc.keys()), {"hooks"})
        self.assertEqual(set(codex_doc["hooks"].keys()), {"Stop"})
        # Removing sole Codex hook deletes empty hooks.json cleanly
        rm_cx, _ = INSTALLER.remove_json_stop_hook(codex_hooks, delete_if_empty=True)
        self.assertEqual(rm_cx, "removed")
        self.assertFalse(codex_hooks.exists())

        # Corrupt JSON and wrong-type JSON must never crash or overwrite
        bad_json = self.root / "corrupt.json"
        bad_json.write_text("{not valid", encoding="utf-8")
        bad_st, _ = INSTALLER.upsert_json_stop_hook(bad_json, cmd)
        self.assertEqual(bad_st, "error")
        self.assertEqual(bad_json.read_text(encoding="utf-8"), "{not valid")

        for bad_doc in ('{"hooks": "oops"}', '{"hooks": []}', '{"hooks": {"Stop": 123}}'):
            bad_json.write_text(bad_doc, encoding="utf-8")
            st_bad, _ = INSTALLER.upsert_json_stop_hook(bad_json, cmd)
            self.assertEqual(st_bad, "error", f"Should reject wrong-type JSON: {bad_doc}")
            self.assertEqual(bad_json.read_text(encoding="utf-8"), bad_doc)

        # Explicit null hooks / hooks.Stop should succeed cleanly without crashing
        null_json = self.root / "null_hooks.json"
        null_json.write_text('{"hooks": {"Stop": null}}', encoding="utf-8")
        st_null, _ = INSTALLER.upsert_json_stop_hook(null_json, cmd)
        self.assertEqual(st_null, "installed")
        self.assertTrue(INSTALLER.has_managed_json_stop_hook(null_json))

        # Dotfile manager symlink (GNU Stow / chezmoi) must be preserved across writes and uninstalls
        real_target = self.root / "dotfiles" / "claude_settings.json"
        real_target.parent.mkdir(parents=True, exist_ok=True)
        real_target.write_text('{"theme": "light"}\n', encoding="utf-8")
        link_path = self.root / "linked_settings.json"
        link_path.symlink_to(real_target)
        st_link, _ = INSTALLER.upsert_json_stop_hook(link_path, cmd)
        self.assertEqual(st_link, "installed")
        self.assertTrue(link_path.is_symlink(), "Symlink must not be replaced by a regular file")
        self.assertTrue(INSTALLER.has_managed_json_stop_hook(real_target))
        rm_link, _ = INSTALLER.remove_json_stop_hook(link_path, delete_if_empty=True)
        self.assertEqual(rm_link, "removed")
        self.assertTrue(link_path.is_symlink(), "Uninstall must preserve dotfile symlink")

    def test_offline_e2e_install_coverage_gate_doctor_and_uninstall(self) -> None:
        userdata = self.t3_home / "userdata"
        agy_profile = userdata / "providers" / "antigravity" / "testhash"
        (agy_profile / "config").mkdir(parents=True, exist_ok=True)
        custom_claude = self.root / "custom-claude-home"
        custom_codex = self.root / "custom-codex-home"
        custom_oc = self.root / "custom-opencode-home"
        custom_claude.mkdir()
        custom_codex.mkdir()
        custom_oc.mkdir()

        t3_settings = {
            "providerInstances": {
                "antigravity": {"driver": "antigravity", "enabled": True},
                "claude-custom": {"driver": "claudeAgent", "enabled": True, "config": {"homePath": str(custom_claude)}},
                "codex-custom": {"driver": "codex", "enabled": True, "config": {"homePath": str(custom_codex)}},
                "opencode-custom": {
                    "driver": "opencode",
                    "enabled": True,
                    "environment": [{"name": "OPENCODE_CONFIG_DIR", "value": str(custom_oc)}],
                },
                "fx-unhooked": {"driver": "fx", "enabled": True},
            }
        }
        (userdata / "settings.json").write_text(json.dumps(t3_settings), encoding="utf-8")
        cs = userdata / "client-settings.json"
        cs.write_text('{"notificationMode":"sound","theme":"dark"}', encoding="utf-8")

        with mock.patch.dict(os.environ, self.env, clear=True):
            # 1. Install with safe --mute-t3 -> MUST refuse to mute T3 because `fx` is unhooked!
            rc = INSTALLER.run_install_or_sync(
                REPO_ROOT,
                selected=set(INSTALLER.ALL_TARGETS),
                explicit=set(),
                mute_mode="safe",
                quiet=True,
                configure_audio=False,
            )
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(cs.read_text(encoding="utf-8"))["notificationMode"], "sound")

            # Verify all 4 providers were wired at their custom homes + XDG core + shim
            app_dir = self.xdg_data / "warcraft-research-complete" / "app"
            self.assertTrue((app_dir / "scripts" / "play-sound.py").is_file())
            self.assertTrue((self.bin_dir / "warcraft-sound").is_file())
            self.assertTrue((agy_profile / "config" / "plugins" / "warcraft-research-complete" / "hooks.json").is_file())
            self.assertTrue(INSTALLER.has_managed_json_stop_hook(custom_claude / "settings.json"))
            self.assertTrue(INSTALLER.has_managed_json_stop_hook(custom_codex / "hooks.json"))
            oc_js = custom_oc / "plugins" / "warcraft-research-complete.js"
            self.assertTrue(oc_js.is_file())
            self.assertIn(str(app_dir / "scripts" / "play-sound.py"), oc_js.read_text(encoding="utf-8"))

            # Verify installed T3 Antigravity hooks.json uses GUI-safe absolute path and preserves adapters/
            installed_t3_plugin = agy_profile / "config" / "plugins" / "warcraft-research-complete"
            self.assertTrue((installed_t3_plugin / "adapters" / "opencode" / "warcraft-research-complete.js").is_file())
            installed_hooks = json.loads((installed_t3_plugin / "hooks.json").read_text(encoding="utf-8"))
            agy_cmd = installed_hooks["warcraft-research-complete"]["Stop"][0]["command"]
            self.assertIn(str(app_dir / "scripts" / "play-sound.py"), agy_cmd)
            self.assertIn("--source antigravity", agy_cmd)

            # Verify re-running install.sh --only claude --skip-fetch preserves existing user config.json and persists autoFetch=false!
            self.cfg.write_text(json.dumps({"language": "ru", "faction": "undead"}), encoding="utf-8")
            rc_keep = INSTALLER.main(["--only", "claude", "--skip-fetch", "--quiet"])
            self.assertEqual(rc_keep, 0)
            cfg_after_offline = json.loads(self.cfg.read_text(encoding="utf-8"))
            self.assertEqual(cfg_after_offline["language"], "ru")
            self.assertIs(cfg_after_offline["autoFetch"], False)

            # Verify --faction alone updates ONLY faction without resetting language back to babylon!
            rc_fac = INSTALLER.main(["--only", "claude", "--faction", "orc", "--skip-fetch", "--quiet"])
            self.assertEqual(rc_fac, 0)
            cfg_after_fac = json.loads(self.cfg.read_text(encoding="utf-8"))
            self.assertEqual(cfg_after_fac["language"], "ru")
            self.assertEqual(cfg_after_fac["faction"], "orc")

            # Verify unified CLI `warcraft-sound --version`, `auto-fetch`, and `install --dry-run`
            ver_res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "wrc_cli.py"), "--version"],
                env=self.env,
                text=True,
                capture_output=True,
            )
            self.assertEqual(ver_res.returncode, 0)
            self.assertIn("2.2.0", ver_res.stdout)

            af_res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "wrc_cli.py"), "auto-fetch", "on"],
                env=self.env,
                text=True,
                capture_output=True,
            )
            self.assertEqual(af_res.returncode, 0)
            self.assertIs(json.loads(self.cfg.read_text(encoding="utf-8"))["autoFetch"], True)

            dry_res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "wrc_cli.py"), "install", "--dry-run"],
                env=self.env,
                text=True,
                capture_output=True,
            )
            self.assertEqual(dry_res.returncode, 0)
            self.assertIn("dry-run", dry_res.stdout)

            # Verify --uninstall --skip opencode preserves core app & shim
            rc_partial_u = INSTALLER.main(["--uninstall", "--skip", "opencode"])
            self.assertEqual(rc_partial_u, 0)
            self.assertTrue(app_dir.is_dir(), "Partial uninstall with --skip must preserve core app")
            self.assertTrue((self.bin_dir / "warcraft-sound").is_file())
            self.assertTrue(oc_js.is_file())

            # Verify corrupt T3 settings.json blocks safe --mute-t3
            (userdata / "settings.json").write_text("{corrupt", encoding="utf-8")
            INSTALLER.mute_t3_chime(INSTALLER.inspect_t3_settings(), {"t3", "claude", "codex", "opencode"}, force=False)
            self.assertEqual(json.loads(cs.read_text(encoding="utf-8"))["notificationMode"], "sound")
            (userdata / "settings.json").write_text(json.dumps(t3_settings), encoding="utf-8")

            # Verify Codex config.toml read-only doctor warning detection
            (custom_codex / "config.toml").write_text("[features]\nhooks = false\n", encoding="utf-8")
            warns = INSTALLER.check_codex_config_toml(custom_codex)
            self.assertTrue(any("disabled" in w for w in warns))

            # 2. Force mute -> mutes T3 & preserves backup, then restore brings back "sound"
            INSTALLER.run_install_or_sync(
                REPO_ROOT,
                selected=set(INSTALLER.ALL_TARGETS),
                explicit=set(),
                mute_mode="force",
                quiet=True,
                configure_audio=False,
            )
            self.assertEqual(json.loads(cs.read_text(encoding="utf-8"))["notificationMode"], "off")
            self.assertTrue(Path(f"{cs}.bak").is_file())

            # 3. Uninstall with restore_t3 -> cleans up hooks, plugin, app, shim & restores T3 sound
            rc_u = INSTALLER.run_uninstall(
                selected=set(INSTALLER.ALL_TARGETS),
                remove_core=True,
                restore_t3=True,
            )
            self.assertEqual(rc_u, 0)
            self.assertEqual(json.loads(cs.read_text(encoding="utf-8"))["notificationMode"], "sound")
            self.assertFalse(INSTALLER.has_managed_json_stop_hook(custom_claude / "settings.json"))
            self.assertFalse((custom_codex / "hooks.json").exists())
            self.assertFalse(oc_js.exists())
            self.assertFalse(app_dir.exists())
            self.assertFalse((self.bin_dir / "warcraft-sound").exists())

    def test_opencode_js_plugin_v1_and_v2_runtime_contract(self) -> None:
        if not shutil.which("node"):
            self.skipTest("node not installed")
        tpl = ADAPTERS_DIR / "opencode" / "warcraft-research-complete.js"
        # Render plugin pointing to a tiny fake python script that logs invocations to a file
        log_file = self.root / "oc_calls.jsonl"
        fake_play = self.root / "fake_play.py"
        fake_play.write_text(
            f"import json, sys\nwith open({str(log_file)!r}, 'a', encoding='utf-8') as f: f.write(json.dumps(sys.argv[1:]) + '\\n')\n",
            encoding="utf-8",
        )
        rendered = self.root / "plugin.mjs"
        INSTALLER.install_opencode_plugin(self.root / "oc", tpl, sys.executable, fake_play)
        installed_js = self.root / "oc" / "plugins" / "warcraft-research-complete.js"
        installed_js.rename(rendered)

        harness = f"""
import plugin from {json.dumps(rendered.as_uri())};
if (plugin.id !== "warcraft-research-complete") throw new Error("bad id");

// 1. Test OpenCode v1 lifecycle (including fast-delete race before session.idle!)
const v1 = await plugin.server({{ client: {{ session: {{ get: async () => undefined }} }} }});
await v1.event({{ event: {{ type: "session.created", properties: {{ info: {{ id: "t3gen", title: "T3 Code generateThreadTitle" }} }} }} }});
await v1.event({{ event: {{ type: "session.deleted", properties: {{ info: {{ id: "t3gen" }} }} }} }}); // Fast T3 finalizer delete!
await v1.event({{ event: {{ type: "session.idle", properties: {{ sessionID: "t3gen" }} }} }}); // MUST STILL BE SKIPPED via tombstone
await v1.event({{ event: {{ type: "session.created", properties: {{ info: {{ id: "sub1", parentID: "root1", title: "Subagent" }} }} }} }});
await v1.event({{ event: {{ type: "session.idle", properties: {{ sessionID: "sub1" }} }} }}); // MUST PASS --subagent
await v1.event({{ event: {{ type: "session.created", properties: {{ info: {{ id: "main1", title: "Build feature" }} }} }} }});
await v1.event({{ event: {{ type: "session.idle", properties: {{ sessionID: "main1" }} }} }}); // MUST PLAY
await v1.event({{ event: {{ type: "session.idle", properties: {{ sessionID: "preexisting-session" }} }} }}); // MUST FAIL OPEN & PLAY

// 2. Test OpenCode v2 lifecycle (ctx.event.subscribe + fast-delete race + session.execution.succeeded)
const v2Events = [
  {{ type: "session.created", data: {{ sessionID: "v2gen", title: "T3 Code generateBranchName" }} }},
  {{ type: "session.deleted", data: {{ sessionID: "v2gen" }} }},
  {{ type: "session.execution.succeeded", data: {{ sessionID: "v2gen" }} }},
  {{ type: "session.created", data: {{ sessionID: "v2main", title: "Fix bug" }} }},
  {{ type: "session.execution.succeeded", data: {{ sessionID: "v2main" }} }},
];
const cleanup = plugin.setup({{
  event: {{
    async *subscribe() {{
      for (const ev of v2Events) yield ev;
    }},
  }},
  session: {{ get: async () => null }},
}});
await new Promise((r) => setTimeout(r, 350));
cleanup();
"""
        res = subprocess.run(["node", "--input-type=module", "-e", harness], text=True, capture_output=True)
        self.assertEqual(res.returncode, 0, f"Node harness failed: {res.stderr}")
        lines = [json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        # Expect exactly 4 calls: sub1 (with --subagent), main1 (v1), preexisting-session (v1 fail-open), v2main (v2); both T3 Code title-gen skipped!
        self.assertEqual(len(lines), 4, f"Unexpected OpenCode calls: {lines}")
        sub_calls = [c for c in lines if "--subagent" in c]
        root_calls = [c for c in lines if "--subagent" not in c]
        self.assertEqual(len(sub_calls), 1)
        self.assertEqual(len(root_calls), 3)


class TestResilientFetcher(unittest.TestCase):
    def test_strict_url_validation_and_option_terminator(self) -> None:
        self.assertEqual(FETCH.validate_download_url("https://raw.githubusercontent.com/a/b/c.wav"), "https")
        self.assertEqual(FETCH.validate_download_url("http://127.0.0.1:8080/a.wav"), "http")
        self.assertEqual(FETCH.validate_download_url("http://localhost:8080/a.wav"), "http")
        for bad in (
            "http://example.com/a.wav",
            "http://localhost:80@evil.com/a.wav",
            "https://user:pass@raw.githubusercontent.com/a.wav",
            "https://raw.githubusercontent.com/a.wav\r\nX-Test: 1",
            "file:///etc/passwd",
            "ftp://example.com/a.wav",
        ):
            with self.assertRaises(RuntimeError, msg=f"Should reject unsafe URL: {bad}"):
                FETCH.validate_download_url(bad)

        # `--` must stop option parsing so malicious config tokens cannot inject `--dest`
        with self.assertRaises(SystemExit):
            FETCH.main(["--quiet", "--", "--dest"])

    def test_world_writable_path_rejected_and_autofetch_respected(self) -> None:
        import stat
        import wrc_core as core

        if os.name != "nt":
            with tempfile.TemporaryDirectory() as td:
                os.chmod(td, 0o777)
                self.assertTrue(core._is_unsafe_path_dir(td))
                fake_py = Path(td) / "python3"
                fake_py.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
                os.chmod(fake_py, 0o755)
                self.assertFalse(core.is_usable_python3(str(fake_py)))
                # Symlink inside a safe dir pointing into a world-writable dir must also be rejected
                with tempfile.TemporaryDirectory() as safe_td:
                    os.chmod(safe_td, 0o755)
                    link_py = Path(safe_td) / "python3"
                    link_py.symlink_to(fake_py)
                    self.assertFalse(core.is_usable_python3(str(link_py)))

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            empty_home = root / "empty_home"
            empty_home.mkdir()
            with mock.patch.dict(
                os.environ,
                {
                    "HOME": str(empty_home),
                    "XDG_DATA_HOME": str(root / "empty_data"),
                    "WARCRAFT_NOTIFY_STATE_DIR": str(root / "state"),
                },
            ):
                with mock.patch.object(core, "trigger_background_fetch") as mock_fetch:
                    cfg = dict(core.DEFAULT_CONFIG, autoFetch=False)
                    played, *_ = core.execute_play(cfg, core.load_catalog(), respect_cooldown=False)
                    self.assertFalse(played)
                    mock_fetch.assert_not_called()

    def test_opencode_adapter_stores_no_raw_titles(self) -> None:
        oc_src = (ADAPTERS_DIR / "opencode" / "warcraft-research-complete.js").read_text(encoding="utf-8")
        self.assertNotIn("next.title =", oc_src)
        self.assertIn("next.isT3Title =", oc_src)

    def test_python_package_cli_entrypoint(self) -> None:
        src_path = str(REPO_ROOT / "src")
        env = {**os.environ, "PYTHONPATH": src_path}
        res = subprocess.run(
            [sys.executable, "-m", "warcraft_sound.cli", "--version"],
            env=env,
            text=True,
            capture_output=True,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("warcraft-sound 2.2.0", res.stdout)

        # Also verify every force-include source in pyproject.toml exists cleanly
        for rel in ("plugin.json", "hooks.json", "README.md", "LICENSE", "assets/logo.svg", "scripts", "skills", "adapters"):
            self.assertTrue((REPO_ROOT / rel).exists(), f"Missing packaged path: {rel}")

    def test_v22_cursor_hooks_quiet_on_calls_snooze_shell_hook_import_and_fallbacks(self) -> None:
        import wrc_core as core

        # 1. Cursor flat hooks.json round-trip (version: 1, sibling hook preserved, Stow symlink safe, clean delete)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cur_hooks = root / "cursor_hooks.json"
            cur_hooks.write_text(
                json.dumps(
                    {
                        "version": 1,
                        "hooks": {
                            "beforeShellExecution": [{"command": "echo check"}],
                            "stop": [{"command": "echo user-stop"}],
                        },
                    }
                ),
                encoding="utf-8",
            )
            cmd = "/opt/homebrew/bin/python3 -S -B /tmp/app/scripts/play-sound.py --source cursor --wrc-managed"
            st1, _ = INSTALLER.upsert_cursor_stop_hook(cur_hooks, cmd)
            st2, _ = INSTALLER.upsert_cursor_stop_hook(cur_hooks, cmd)
            self.assertEqual(st1, "installed")
            self.assertEqual(st2, "installed")
            doc = json.loads(cur_hooks.read_text(encoding="utf-8"))
            self.assertEqual(doc["version"], 1)
            self.assertEqual(len(doc["hooks"]["beforeShellExecution"]), 1)
            stop_cmds = [x["command"] for x in doc["hooks"]["stop"]]
            self.assertEqual(stop_cmds, ["echo user-stop", cmd])
            self.assertTrue(INSTALLER.has_managed_cursor_stop_hook(cur_hooks))

            rm_st, _ = INSTALLER.remove_cursor_stop_hook(cur_hooks)
            self.assertEqual(rm_st, "removed")
            after = json.loads(cur_hooks.read_text(encoding="utf-8"))
            self.assertEqual([x["command"] for x in after["hooks"]["stop"]], ["echo user-stop"])

            # Sole managed Cursor hook -> removes empty hooks.json cleanly (even with version: 1)
            sole = root / "sole_cursor.json"
            INSTALLER.upsert_cursor_stop_hook(sole, cmd)
            self.assertEqual(json.loads(sole.read_text(encoding="utf-8"))["version"], 1)
            rm_sole, _ = INSTALLER.remove_cursor_stop_hook(sole)
            self.assertEqual(rm_sole, "removed")
            self.assertFalse(sole.exists())

        # 2. Snooze duration parser + execute_play suppression + quietOnCalls suppression
        self.assertEqual(core.parse_duration_seconds("30m"), 1800.0)
        self.assertEqual(core.parse_duration_seconds("1h30m"), 5400.0)
        self.assertEqual(core.parse_duration_seconds("90s"), 90.0)
        self.assertEqual(core.parse_duration_seconds("15"), 900.0)
        for bad_d in ("", "0", "0.5s", "-5m", "99h", "abc"):
            with self.assertRaises(ValueError):
                core.parse_duration_seconds(bad_d)

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            sounds = root / "data" / "warcraft-research-complete" / "sounds" / "en"
            sounds.mkdir(parents=True)
            (sounds / "human.wav").write_bytes(b"RIFF0000WAVEfmt ")
            env_vars = {
                "HOME": str(root / "home"),
                "XDG_DATA_HOME": str(root / "data"),
                "WARCRAFT_NOTIFY_STATE_DIR": str(root / "state"),
            }
            (root / "home").mkdir()
            with mock.patch.dict(os.environ, env_vars):
                cat = core.load_catalog()
                cfg = dict(core.DEFAULT_CONFIG, language="en", faction="human", cooldownSec=0.0, quietOnCalls=True)
                with mock.patch.object(core, "play_detached", return_value=True) as mock_play:
                    # Active mic blocks playback when quietOnCalls=True
                    with mock.patch.object(core, "is_call_or_mic_active", return_value=True):
                        ok, *_ = core.execute_play(cfg, cat, respect_cooldown=False)
                        self.assertFalse(ok)
                        mock_play.assert_not_called()
                        # Disabling quietOnCalls allows playback
                        ok2, *_ = core.execute_play({**cfg, "quietOnCalls": False}, cat, respect_cooldown=False)
                        self.assertTrue(ok2)
                        self.assertEqual(mock_play.call_count, 1)

                    # Snooze blocks playback until cleared
                    with mock.patch.object(core, "is_call_or_mic_active", return_value=False):
                        core.set_snooze(600)
                        self.assertGreater(core.read_snooze_remaining(), 500)
                        ok3, *_ = core.execute_play(cfg, cat, respect_cooldown=False)
                        self.assertFalse(ok3)
                        core.set_snooze(None)
                        self.assertEqual(core.read_snooze_remaining(), 0.0)
                        ok4, *_ = core.execute_play(cfg, cat, respect_cooldown=False)
                        self.assertTrue(ok4)

        # 3. shell-hook zsh & fish generation (+ zsh syntax validation if zsh present)
        for sh in ("zsh", "fish"):
            res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "wrc_cli.py"), "shell-hook", sh, "--min-seconds", "45"],
                text=True,
                capture_output=True,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("warcraft-sound play --source shell", res.stdout)
            if sh == "zsh" and shutil.which("zsh"):
                syn = subprocess.run(["zsh", "-n"], input=res.stdout, text=True, capture_output=True)
                self.assertEqual(syn.returncode, 0, f"Generated zsh hook syntax invalid: {syn.stderr}")
                # Verify quoted env assignments and sudo flags extract the real command word (e.g. 'vim')
                probe = (
                    res.stdout
                    + '\n_wrc_preexec \'FOO="a b" vim file.txt\'; print -r -- "$_wrc_cmd_word"'
                    + '\n_wrc_preexec \'sudo -E /usr/bin/vim file.txt\'; print -r -- "$_wrc_cmd_word"'
                    + '\n_wrc_preexec \'python3 train.py\'; print -r -- "$_wrc_cmd_word"\n'
                )
                pr = subprocess.run(["zsh", "-f"], input=probe, text=True, capture_output=True)
                self.assertEqual(pr.returncode, 0, pr.stderr)
                self.assertEqual(pr.stdout.strip().splitlines(), ["vim", "vim", "python3"])
            if sh == "fish":
                self.assertIn("disown $_wrc_pid", res.stdout)
                self.assertNotIn("\n    disown 2>/dev/null", res.stdout)

        # 4. Offline SHA-256 import <dir>
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            import_src = root / "pack"
            import_src.mkdir()
            cat = core.load_catalog()
            target_sha = cat["languages"]["en"]["voices"]["human"]["sha256"]
            # Use fake catalog override to test import with small synthetic payload matching hash
            payload = b"RIFF9999WAVEfmt synthetic-import"
            synth_sha = hashlib.sha256(payload).hexdigest()
            (import_src / "random_name.wav").write_bytes(payload)
            (import_src / "junk.wav").write_bytes(b"not-a-match")
            if hasattr(os, "mkfifo"):
                os.mkfifo(import_src / "hang_trap.wav")
            synth_cat = {
                "languages": {
                    "en": {"voices": {"human": {"file": "human.wav", "sha256": synth_sha}}}
                }
            }
            wrc_cli_mod = load_module("wrc_cli_import_test", SCRIPTS_DIR / "wrc_cli.py")
            with mock.patch.dict(os.environ, {"XDG_DATA_HOME": str(root / "xdg_data")}):
                rc = wrc_cli_mod._cmd_import([str(import_src)], synth_cat)
                self.assertEqual(rc, 0)
                imported_file = root / "xdg_data" / "warcraft-research-complete" / "sounds" / "en" / "human.wav"
                self.assertTrue(imported_file.is_file())
                self.assertEqual(imported_file.read_bytes(), payload)
                self.assertEqual(len(target_sha), 64)

        # 5. fallbackUrls mirror failover in fetch.py
        mirror_bytes = b"RIFF0000WAVEfmt mirror-audio-ok"
        mirror_sha = hashlib.sha256(mirror_bytes).hexdigest()

        class MirrorHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/mirror.wav":
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(mirror_bytes)
                else:
                    self.send_response(404)
                    self.end_headers()

            def log_message(self, *args):
                pass

        with socketserver.TCPServer(("127.0.0.1", 0), MirrorHandler) as srv:
            port = srv.server_address[1]
            th = threading.Thread(target=srv.serve_forever, daemon=True)
            th.start()
            try:
                with tempfile.TemporaryDirectory() as td:
                    st, _, _, _ = FETCH.fetch_clip(
                        "en",
                        "human",
                        {
                            "file": "human.wav",
                            "label": "Knight",
                            "quote": "Research complete.",
                            "url": f"http://127.0.0.1:{port}/dead.wav",
                            "fallbackUrls": [f"http://127.0.0.1:{port}/mirror.wav"],
                            "sha256": mirror_sha,
                        },
                        Path(td),
                        retries=2,
                    )
                    self.assertEqual(st, "dl")
                    self.assertEqual((Path(td) / "en" / "human.wav").read_bytes(), mirror_bytes)
            finally:
                srv.shutdown()

    def test_partial_failure_and_retry_against_local_http(self) -> None:
        good_bytes = b"RIFF1234WAVEfmt fake-audio-payload"
        good_sha = hashlib.sha256(good_bytes).hexdigest()
        attempts = {"flaky": 0}

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/good.wav":
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(good_bytes)
                elif self.path == "/flaky.wav":
                    attempts["flaky"] += 1
                    if attempts["flaky"] == 1:
                        self.send_response(503)
                        self.end_headers()
                    else:
                        self.send_response(200)
                        self.end_headers()
                        self.wfile.write(good_bytes)
                else:
                    self.send_response(404)
                    self.end_headers()

            def log_message(self, *args):
                pass

        with socketserver.TCPServer(("127.0.0.1", 0), Handler) as srv:
            port = srv.server_address[1]
            th = threading.Thread(target=srv.serve_forever, daemon=True)
            th.start()
            try:
                with tempfile.TemporaryDirectory() as td:
                    dest = Path(td)
                    st, _, _, _ = FETCH.fetch_clip(
                        "en",
                        "flaky",
                        {"file": "flaky.wav", "label": "Flaky", "quote": "Hi", "url": f"http://127.0.0.1:{port}/flaky.wav", "sha256": good_sha},
                        dest,
                        retries=3,
                    )
                    self.assertEqual(st, "dl")
                    self.assertGreaterEqual(attempts["flaky"], 2)

                    st2, _, _, _ = FETCH.fetch_clip(
                        "en",
                        "dead",
                        {"file": "dead.wav", "label": "Dead", "quote": "Hi", "url": f"http://127.0.0.1:{port}/404.wav", "sha256": good_sha},
                        dest,
                        retries=2,
                    )
                    self.assertEqual(st2, "err")
                    self.assertEqual(list((dest / "en").glob("*.tmp")), [])
            finally:
                srv.shutdown()


if __name__ == "__main__":
    unittest.main()
