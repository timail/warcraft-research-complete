---
name: warcraft-sound
description: >-
  Configure Babylon Mode (default random Warcraft III language every turn), pick
  specific languages or a single language, adjust volume, mute/unmute, or test
  authentic Warcraft III completion alerts. Use when the user asks to test, mute,
  switch languages/voices, or configure Warcraft sounds.
---

# Warcraft Research Complete — Babylon Mode Controls

Controls the native Antigravity `Stop` hook that plays authentic Warcraft III completion voice lines in **Babylon Mode** by default (a different random language on every turn, never repeating twice in a row).

## How to Run the Config Helper

Prefer `warcraft-sound` if installed on `$PATH`; otherwise resolve `scripts/configure.sh` relative to this `SKILL.md` file's parent plugin directory (`<plugin_root>/scripts/configure.sh` — do **not** run relative `../../scripts/configure.sh` from a workspace directory).

```bash
# Test Babylon Mode right now
warcraft-sound test

# Enable full Babylon Mode (all 7 authentic completion languages: en, ru, zh-cn, de, fr, cs, pt-br)
warcraft-sound babylon

# Lowkey option: pick a subset of languages (or a single language)
warcraft-sound langs en,ru,zh-cn
warcraft-sound langs ru

# List all languages, voices, quotes, translations, and download status
warcraft-sound list

# Switch voice / faction (or random)
warcraft-sound faction undead
warcraft-sound faction random

# Adjust volume (0.0 – 1.0) or mute / unmute
warcraft-sound volume 0.5
warcraft-sound mute
warcraft-sound enable

# Use any custom local .wav / .mp3 / .aiff file
warcraft-sound custom-sound /path/to/sound.mp3
```
