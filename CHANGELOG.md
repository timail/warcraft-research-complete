# Changelog

## v2.0.0 — Provider-Agnostic Zero-Daemon Multi-Harness Release (2026-12-20)

- **Provider-agnostic architecture (macOS & Linux):** Decoupled the Babylon Mode audio/state engine (`scripts/wrc_core.py`) from thin host adapters (`scripts/wrc_adapters.py`) and installed the core into a provider-neutral XDG home (`~/.local/share/warcraft-research-complete/app/`) with absolute hook paths safe for GUI-launched T3 Code.
- **4 native zero-daemon hooks + universal CLI (`4 + 1`):**
  - **Antigravity** (T3 Code isolated profiles + standalone CLI/App — root `plugin.json`/`hooks.json` remain 100% `agy plugin validate --strict` compliant).
  - **Claude Code** (`~/.claude/settings.json` + custom T3 `homePath` / `CLAUDE_CONFIG_DIR`): native `Stop` hook with `stop_hook_active` loop guard and surgical zero-clobber JSON upsert/removal.
  - **Codex** (`~/.codex/hooks.json` + custom T3 `homePath` / `CODEX_HOME`, automatically symlinked into T3 shadow homes): native `Stop` hook with zero `config.toml` mutation and strict `deny_unknown_fields` compliance.
  - **OpenCode v1 & v2** (`~/.config/opencode/plugins/warcraft-research-complete.js` — unlocks Ollama, DeepSeek, Qwen, GLM, OpenRouter & local open models inside T3 Code and standalone): dual default-export plugin supporting v1 `session.idle` and v2 `session.execution.succeeded`, filtering T3's `"T3 Code *"` title-gen sessions and subagents (`parentID`).
  - **Universal CLI (`warcraft-sound play`)**: one-shot Babylon Mode trigger (with cooldown & lock) for Pi, Cursor, Gemini CLI, shell scripts, or custom hooks.
- **New installer & maintenance UX:**
  - Unified `./scripts/install.sh` (with `./scripts/install-t3.sh` preserved as a wrapper): auto-detects installed providers & T3 `settings.json` custom homes, supports `--only`, `--skip`, `--cli-only`, `--dry-run`, and prints a per-provider receipt.
  - **`warcraft-sound sync`**: auto-wires newly added providers/profiles later without re-cloning.
  - **`warcraft-sound doctor [--fix]`**: checks Python ≥3.9, audio backend, cached clips, hooks, read-only Codex `config.toml` warnings, and T3 coverage.
  - **`warcraft-sound uninstall [--restore-t3]`**: surgically removes only managed hook entries and restores T3 chimes on request.
  - **Coverage-gated `--mute-t3`**: refuses to globally mute T3 Code if unhooked enabled T3 providers remain (unless `--mute-t3=force`).
- **Updated Interactive Babylon Soundboard & synchronized EN/RU/ZH docs.**

## v1.3.0 — Babylon by Default & Interactive Soundboard (2026-12-20)

- **Babylon Mode is now the default** (`language: "babylon"`, `faction: "random"`); picking a subset (`--langs en,ru,zh-cn`) or a single language (`--lang ru`) is now a clean lowkey option.
- **Interactive GitHub Pages Babylon Soundboard** (`docs/index.html`) powered by Web Audio `decodeAudioData()` (Safari/Firefox `nosniff`-safe) with live Spin button, pool customizer, and auto-generated install command.
- **Catalog v3 (honest completion curation + immutable pinning):**
  - Pinned all 37 URLs to immutable 40-character commit SHAs.
  - Tagged clips with `event` (`complete` vs `ready`), `tier` (`research` vs `work` vs `ready`), `translation`, and `flag`.
  - Default Babylon completion pool now uses only the **7 authentic completion languages (30 clips)**; the 7 unit-ready clips (`ko`, `es`, `pl`, `de/orc`, `cs/orc`) are opt-in via `include-ready` or explicit lang.
- **Critical bug fixes:**
  - Replaced `/bin/sh fetch-sounds.sh` background call with direct `sys.executable fetch.py` (fixes Debian/Ubuntu `dash` & Windows crash).
  - Moved runtime state out of `/tmp` to user-private `~/.local/state/warcraft-research-complete` with persistent `state.lock` (`fcntl.flock`/`msvcrt`) and atomic `state.json`.
  - Resilient parallel fetcher (`scripts/fetch.py`): prefers `curl`, 3 retries, 5 MiB cap, partial-failure tolerance (1 dead upstream repo never bricks install).
  - Fixed `install-t3.sh` self-deletion when run in-place, `shellcheck SC2115`, live T3 Code / multi-provider warnings on `--mute-t3`, backup preservation, `--restore-t3`, and global `~/.local/bin/warcraft-sound` CLI shim.
  - Fixed Linux `pw-play` decimal-comma bug (`LC_ALL=C`), MP3 player priority, T3 AppImage `LD_LIBRARY_PATH` sanitization, and WSL fallback.
  - Added automated stdlib test suite (`tests/test_wrc.py`), GitHub Actions CI, weekly 37-URL link-check, Pages workflow, and 100% GitHub Community Health files.
  - Consolidated docs to 3 synchronized READMEs (`README.md`, `docs/README.ru.md`, `docs/README.zh-cn.md`).

## v1.2.0 — Babylon Mode & 10 Languages (2026-12-20)

- Added Babylon Mode (`babylon` / `вавилон`) with uniform language sampling and no-repeat.
- Added Simplified Chinese (`zh-cn`) Warcraft III: Reforged pack (8 lossless WAVs) and expanded voices to 37 clips.

## v1.1.0 — Multilingual Support (2026-12-19)

- Added declarative `catalog.json` covering 9 languages (23 clips).

## v1.0.0 — Initial Release (2026-12-19)

- Native Antigravity `Stop` hook plugin for T3 Code with 5 Russian Warcraft III *"Исследование завершено"* voices.
