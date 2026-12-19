# Warcraft Research Complete — T3 Code & Antigravity Plugin

Native [Google Antigravity](https://antigravity.google/docs/plugins) plugin that plays the iconic Russian **Warcraft III «Исследование завершено»** (*Research complete*) voice line whenever an agent finishes a turn in **T3 Code** or **Antigravity CLI / App**.

## Why this exists

- **T3 Code** currently hardcodes its completion chime inside the signed `app.asar` bundle (no built-in custom sound picker yet; see [`pingdotgg/t3code#376`](https://github.com/pingdotgg/t3code/issues/376)).
- Existing community tools like [`PeonPing/peon-ping`](https://github.com/PeonPing/peon-ping) use an older filesystem-polling watcher (`fswatch` / Python `watchdog` + idle timer) built for the standalone Antigravity IDE directory rather than T3 Code's isolated Antigravity ACP profile.
- This plugin uses Antigravity's **native `Stop` lifecycle hook**:
  - **Zero background daemons or polling** — fires instantly when a turn ends, spawns audio completely detached so the agent loop is never blocked.
  - **T3 Code safe** — installs under `<profile>/config/plugins/` (instead of `config/hooks.json`), so T3 Code keeps its built-in Antigravity text generation (thread titles, commit messages) enabled, and automatically ignores internal `t3-antigravity-text-*` helper calls.
  - **No subagent spam** — uses Antigravity's `rootConversationId` field to play only when the top-level thread finishes, with a configurable cooldown to prevent overlapping audio across parallel threads.
  - **All 5 Russian Warcraft III factions included** (fetched on install with SHA-256 verification, keeping the repository pure MIT code without bundling Blizzard binaries):
    - `human` — Альянс (Рыцарь)
    - `orc` — Орда (Бугай)
    - `undead` — Нежить (Некромант, lossless WAV from [`PeonPing/og-packs`](https://github.com/PeonPing/og-packs))
    - `nightelf` — Ночные эльфы (Часовая)
    - `naga` — Наги
    - `random` — случайная фракция на каждое завершение

## Quick Install (T3 Code on macOS / Linux)

```bash
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete

# Download sounds, install into T3 Code's Antigravity profile, and mute T3's default chime:
./scripts/install-t3.sh --mute-t3
```

Start a new thread in T3 Code (or reload T3 Code) and enjoy!

### Other Install Modes

```bash
# Pick a specific faction right away (human | orc | undead | nightelf | naga | random)
./scripts/install-t3.sh --faction undead --mute-t3

# Install into BOTH T3 Code and standalone Antigravity CLI/App (~/.gemini/config/plugins)
./scripts/install-t3.sh --t3 --agy --mute-t3

# Install only for a single workspace/project (.agents/plugins/)
./scripts/install-t3.sh --workspace /path/to/your/project

# Install via Antigravity CLI directly (for standalone Antigravity CLI / App)
agy plugin install https://github.com/timail/warcraft-research-complete
```

## Configuration & Testing

Configuration lives in `~/.config/warcraft-research-complete/config.json`. You can manage it from the terminal or directly in chat via the bundled `/warcraft-sound` skill:

```bash
# Preview the current sound or a specific faction
./scripts/configure.sh test
./scripts/configure.sh test undead
./scripts/configure.sh test nightelf

# Switch faction
./scripts/configure.sh faction undead
./scripts/configure.sh faction random

# Adjust volume (0.0 - 1.0)
./scripts/configure.sh volume 0.5

# Use any custom local .mp3 / .wav / .aiff file
./scripts/configure.sh custom-sound ~/Music/my-alert.mp3

# Mute / unmute
./scripts/configure.sh disable
./scripts/configure.sh enable
```

## Uninstall

```bash
./scripts/install-t3.sh --uninstall
```

If you used `--mute-t3`, re-enable T3 Code's built-in sound in **Settings → General → Thread notifications** (a backup is also saved at `~/.t3/userdata/client-settings.json.bak`).

## Audio Attribution

Plugin code is licensed under **MIT**. The Warcraft III voice lines are **not committed to this repository**; `./scripts/fetch-sounds.sh` downloads them locally on demand with SHA-256 verification from community non-commercial sound packs ([`PeonPing/og-packs`](https://github.com/PeonPing/og-packs) and [`ZephyrVentum/Warcraft3-Soundboard`](https://github.com/ZephyrVentum/Warcraft3-Soundboard)). Warcraft III audio assets are © Blizzard Entertainment.
