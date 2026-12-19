---
name: warcraft-sound
description: >-
  Configure, switch factions, adjust volume, mute/unmute, or test the Warcraft III
  "Исследование завершено" completion sound notifications. Use when the user asks
  to test, change, or configure the Warcraft notification sound.
---

# Warcraft Research Complete Sound Settings

Manage the Russian Warcraft III **«Исследование завершено»** completion sound played on the Antigravity `Stop` hook.

## Available Factions

- `human` — Alliance Knight (Рыцарь Альянса)
- `orc` — Horde Grunt (Бугай Орды)
- `undead` — Undead Necromancer (Некромант Нежити, lossless WAV)
- `nightelf` — Night Elf Sentinel (Часовая Ночных Эльфов, female voice)
- `naga` — Naga (Наги)
- `random` — Random pick from all five factions on each completion

## Commands

Run the bundled `scripts/configure.sh` helper from the plugin root directory (`../../scripts/configure.sh` relative to this skill directory):

```bash
# Show current config
../../scripts/configure.sh show

# Switch faction
../../scripts/configure.sh faction undead

# Adjust volume (0.0 to 1.0)
../../scripts/configure.sh volume 0.5

# Play a test sound right now (optionally preview another faction)
../../scripts/configure.sh test
../../scripts/configure.sh test nightelf

# Mute / unmute
../../scripts/configure.sh disable
../../scripts/configure.sh enable

# Use any custom local .mp3 / .wav / .aiff sound file
../../scripts/configure.sh custom-sound /path/to/custom.mp3
```

If sounds have not been downloaded yet, run `../../scripts/fetch-sounds.sh` first.
