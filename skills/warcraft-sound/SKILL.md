---
name: warcraft-sound
description: >-
  Configure Babylon Mode (default random Warcraft III language every turn), pick
  specific languages or a single language, sync newly installed providers, run
  diagnostics, adjust volume, mute/unmute, or test authentic Warcraft III
  completion alerts across T3 Code, OpenCode, Claude Code, Codex, Antigravity &
  any CLI. Use when the user asks to test, mute, switch languages/voices, sync
  providers, diagnose hooks, or configure Warcraft sounds.
---

# Warcraft Research Complete — Babylon Mode Controls

Controls the zero-daemon native hooks (Antigravity `Stop`, Claude Code `Stop`, Codex `hooks.json` `Stop`, Cursor `hooks.json` `stop`, OpenCode v1/v2 plugin, opt-in `zsh`/`fish` shell hooks, and universal `warcraft-sound play`) that play authentic Warcraft III completion voice lines in **Babylon Mode** by default (a different random language on every turn, never repeating twice in a row).

## How to Run the Config Helper

Prefer `warcraft-sound` if installed on `$PATH`; otherwise resolve `scripts/configure.sh` relative to this `SKILL.md` file's parent plugin directory (`<plugin_root>/scripts/configure.sh` — do **not** run relative `../../scripts/configure.sh` from a workspace directory).

```bash
# Install / wire providers and download Babylon Mode clips (1-command setup)
warcraft-sound install

# Test Babylon Mode right now (ignores cooldown & quietOnCalls)
warcraft-sound test

# Universal one-shot trigger (respects enabled, snooze, quietOnCalls & cooldown)
warcraft-sound play

# Temporarily pause alerts during meetings (auto-resumes) or toggle mic-aware quietOnCalls
warcraft-sound snooze 1h
warcraft-sound snooze off
warcraft-sound quiet-on-calls on

# Opt-in zsh / fish shell hook for long builds (cargo / docker / pytest; no rc edits)
warcraft-sound shell-hook zsh --min-seconds 30
warcraft-sound shell-hook fish --min-seconds 30

# Offline SHA-256 audio import from a local directory
warcraft-sound import /path/to/wc3-audio

# Enable full Babylon Mode (all 7 authentic completion languages: en, ru, zh-cn, de, fr, cs, pt-br)
warcraft-sound babylon

# Lowkey option: pick a subset of languages (or a single language)
warcraft-sound langs en,ru,zh-cn
warcraft-sound langs ru

# List all languages, voices, quotes, translations, and download status
warcraft-sound list

# Sync newly installed providers / T3 Code profiles (no git re-clone needed)
warcraft-sound sync

# Diagnose Python, audio player, clips, hooked providers, Codex config.toml & T3 coverage
warcraft-sound doctor
warcraft-sound doctor --fix

# Switch voice / faction (or random)
warcraft-sound faction undead
warcraft-sound faction random

# Adjust volume (0.0 – 1.0), toggle background auto-fetch, or mute / unmute
warcraft-sound volume 0.5
warcraft-sound auto-fetch off
warcraft-sound mute
warcraft-sound enable

# Use any custom local .wav / .mp3 / .aiff file
warcraft-sound custom-sound /path/to/sound.mp3

# Show installed version or clean uninstall (optionally restoring T3 Code's original notificationMode)
warcraft-sound --version
warcraft-sound uninstall --restore-t3
```
