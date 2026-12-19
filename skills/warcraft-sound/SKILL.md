---
name: warcraft-sound
description: >-
  Configure language, Babylon random-language mode, faction voice, volume, mute/unmute,
  or test authentic Warcraft III "Research complete" / "Job's done" completion sounds
  across 10 languages. Use when the user asks to enable Babylon mode, test, switch
  languages/voices, or configure Warcraft alerts.
---

# Warcraft Research Complete Sound Settings

Manage authentic Warcraft III completion voice lines played on the Antigravity `Stop` hook across **10 languages** (`en`, `ru`, `zh-cn`, `de`, `fr`, `cs`, `ko`, `es`, `pt-br`, `pl`) plus **Babylon mode** (`babylon` / `вавилон` — picks a different random language on every turn without repeating!).

## Available Languages & Voices (37 authentic clips)

Run `../../scripts/configure.sh list` (relative to this skill directory) to inspect all languages, voices, quotes, and local download status:

- `babylon` / `вавилон`: Uniform random language on every turn (never repeats the same language twice in a row!)
- `en` (English): `human`, `orc`, `undead`, `nightelf`, `naga`, `peon`, `peasant`, `acolyte`, `random`
- `ru` (Русский): `human`, `orc`, `undead`, `nightelf`, `naga`, `peon`, `peasant`, `acolyte`, `random`
- `zh-cn` (简体中文): `human`, `orc`, `undead`, `nightelf`, `naga`, `peon`, `peasant`, `acolyte`, `random`
- `de` (Deutsch): `undead`, `acolyte`, `orc`, `random`
- `fr` (Français): `human`, `orc`, `random`
- `cs` (Čeština): `human`, `orc`, `random`
- `ko` (한국어): `human`, `orc`, `random`
- `es` (Español): `orc`, `human`, `random`
- `pt-br` (Português BR): `human`
- `pl` (Polski): `orc`

## Commands

Run `../../scripts/configure.sh` (relative to this skill directory):

```bash
# Enable Babylon mode across all 10 languages (or a custom subset)
../../scripts/configure.sh babylon
../../scripts/configure.sh babylon en,ru,zh-cn,de,fr

# List all 10 languages, 37 voices, quotes, and download status
../../scripts/configure.sh list

# Switch to a specific language (auto-downloads & SHA-256 verifies the pack)
../../scripts/configure.sh lang en
../../scripts/configure.sh lang ru
../../scripts/configure.sh lang zh-cn

# Switch voice / faction
../../scripts/configure.sh faction undead
../../scripts/configure.sh faction random

# Test current mode or preview Babylon / any language
../../scripts/configure.sh test
../../scripts/configure.sh test babylon
../../scripts/configure.sh test zh-cn undead

# Adjust volume (0.0 – 1.0) or mute / unmute
../../scripts/configure.sh volume 0.5
../../scripts/configure.sh disable
../../scripts/configure.sh enable
```
