---
name: warcraft-sound
description: >-
  Configure language, faction voice, volume, mute/unmute, or test the Warcraft III
  "Research complete" / "Job's done" completion sound notifications across 9 languages.
  Use when the user asks to test, change language/voice, or configure Warcraft alerts.
---

# Warcraft Research Complete Sound Settings

Manage the Warcraft III completion voice lines played on the Antigravity `Stop` hook across **9 languages** (`en`, `ru`, `de`, `fr`, `cs`, `pt-br`, `es`, `pl`, `ko`, or `random`).

## Available Languages & Voices

Run `../../scripts/configure.sh list` (relative to this skill directory) to inspect all languages, voices, quotes, and local download status:

- `en` (English): `human`, `orc`, `undead`, `nightelf`, `naga`, `peon`, `peasant`, `random`
- `ru` (Русский): `human`, `orc`, `undead`, `nightelf`, `naga`, `peon`, `acolyte`, `random`
- `de` (Deutsch): `undead`, `acolyte`, `random`
- `fr` (Français): `human`, `orc`, `random`
- `cs` (Čeština): `human`
- `pt-br` (Português BR): `human`
- `es` (Español): `orc`
- `pl` (Polski): `orc`
- `ko` (한국어): `orc`

## Commands

Run the bundled `scripts/configure.sh` helper from the plugin root (`../../scripts/configure.sh` relative to this skill directory):

```bash
# Show current config or list all languages & voices
../../scripts/configure.sh show
../../scripts/configure.sh list

# Switch language (automatically downloads & verifies that language pack)
../../scripts/configure.sh lang en
../../scripts/configure.sh lang ru
../../scripts/configure.sh lang de
../../scripts/configure.sh lang random

# Switch voice / faction
../../scripts/configure.sh faction undead
../../scripts/configure.sh faction random

# Adjust volume (0.0 to 1.0)
../../scripts/configure.sh volume 0.5

# Play a test sound now (current config, or preview any lang/faction)
../../scripts/configure.sh test
../../scripts/configure.sh test de undead
../../scripts/configure.sh test fr orc

# Mute / unmute
../../scripts/configure.sh disable
../../scripts/configure.sh enable

# Use any custom local .mp3 / .wav / .aiff sound file
../../scripts/configure.sh custom-sound /path/to/custom.mp3
```
