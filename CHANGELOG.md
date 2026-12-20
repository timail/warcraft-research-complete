# Changelog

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
