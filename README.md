<p align="center">
  <img src="assets/logo.svg" alt="Warcraft Research Complete" width="96" height="96" />
</p>

<h1 align="center">Warcraft Research Complete</h1>

<p align="center">
  Native <strong>Google Antigravity</strong> plugin for <strong>T3 Code</strong>, <strong>Antigravity CLI</strong>, and <strong>Antigravity App</strong> that plays iconic <strong>Warcraft III</strong> completion voice lines (<em>"Research complete"</em> / <em>"Job's done"</em>) in <strong>9 languages</strong> when an agent finishes a turn.
</p>

<p align="center">
  <strong>English</strong> ·
  <a href="docs/README.ru.md">Русский</a> ·
  <a href="docs/README.de.md">Deutsch</a> ·
  <a href="docs/README.fr.md">Français</a> ·
  <a href="docs/README.es.md">Español</a> ·
  <a href="docs/README.pt-br.md">Português (BR)</a> ·
  <a href="docs/README.cs.md">Čeština</a> ·
  <a href="docs/README.pl.md">Polski</a> ·
  <a href="docs/README.ko.md">한국어</a>
</p>

---

## Why this exists

- **T3 Code** hardcodes its completion chime inside the signed `app.asar` bundle with no built-in custom sound picker yet (see [`pingdotgg/t3code#376`](https://github.com/pingdotgg/t3code/issues/376)).
- Legacy watchers like [`PeonPing/peon-ping`](https://github.com/PeonPing/peon-ping)'s Antigravity adapter rely on a background filesystem-polling daemon (`fswatch` / Python `watchdog` + idle timer) aimed at the old Antigravity IDE directory rather than T3 Code's isolated Antigravity ACP profile.
- This plugin uses Antigravity's **native `Stop` lifecycle hook**:
  - **Zero background daemons or polling** — fires instantly when a turn finishes and spawns detached audio playback (`afplay` on macOS, `pw-play`/`paplay`/`ffplay`/`mpg123`/`aplay` on Linux, PowerShell on Windows) in ~45 ms.
  - **T3 Code safe** — installs into `<profile>/config/plugins/` instead of `config/hooks.json`, keeping T3 Code's built-in Antigravity text generation (thread titles, commit messages) intact and skipping internal `t3-antigravity-text-*` helper runs.
  - **No subagent spam or overlapping clips** — checks `rootConversationId` to notify only on top-level threads, skips `USER_CANCELED` / non-idle stops, and applies a configurable cooldown across parallel threads.
  - **Clean MIT repo** — Blizzard audio files are never committed; `./scripts/fetch-sounds.sh` downloads only the language pack(s) you want with strict SHA-256 verification.

## Supported Languages & Voices (9 languages, 23 verified clips)

| Code | Language | Available voices (`--faction`) | Quotes |
| :--- | :--- | :--- | :--- |
| `en` | English | `human`, `orc`, `undead`, `nightelf`, `naga`, `peon`, `peasant`, `random` | *"Research complete."* / *"Research finished."* / *"Work complete."* / *"Job's done!"* |
| `ru` | Русский | `human`, `orc`, `undead`, `nightelf`, `naga`, `peon`, `acolyte`, `random` | *«Исследование завершено.»* / *«Дело сделано!»* / *«Постройка завершена.»* |
| `de` | Deutsch | `undead`, `acolyte`, `random` | *"Forschung abgeschlossen."* / *"Die Beschwörung ist abgeschlossen."* |
| `fr` | Français | `human`, `orc`, `random` | *"Travail terminé."* / *"Travail terminé !"* |
| `cs` | Čeština | `human` | *"Jsem hotov!"* |
| `pt-br` | Português (BR) | `human` | *"Tarefa cumprida!"* |
| `es` | Español | `orc` | *"¡Listo para la acción!"* |
| `pl` | Polski | `orc` | *"Ja to zrobię!"* |
| `ko` | 한국어 | `orc` | *"준비 완료!"* |

> You can also set `lang` to `random` to randomize across all downloaded languages, or point `custom-sound` to any local `.wav` / `.mp3` / `.aiff` file.

## Quick Install (T3 Code)

```bash
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete

# Auto-detect your OS locale (or specify --lang en / ru / de / fr / all),
# install into T3 Code's Antigravity profile, and mute T3's default chime:
./scripts/install-t3.sh --mute-t3
```

Start a new thread in T3 Code (or reload T3 Code) and enjoy!

### More Install Options

```bash
# Pick language & voice explicitly
./scripts/install-t3.sh --lang en --faction human --mute-t3
./scripts/install-t3.sh --lang ru --faction undead --mute-t3
./scripts/install-t3.sh --lang de --mute-t3

# Download all 9 languages at once
./scripts/install-t3.sh --lang all --mute-t3

# Install for BOTH T3 Code and standalone Antigravity CLI/App
./scripts/install-t3.sh --t3 --agy --mute-t3

# Install for a single project workspace only (.agents/plugins/)
./scripts/install-t3.sh --workspace /path/to/your/project

# Install via Antigravity CLI directly (standalone Antigravity CLI / App)
agy plugin install https://github.com/timail/warcraft-research-complete
```

## Configuration & Testing

Settings live in `~/.config/warcraft-research-complete/config.json`. Manage them from your terminal or directly in chat via the bundled `/warcraft-sound` skill:

```bash
# List all 9 languages, voices, quotes, and download status
./scripts/configure.sh list

# Switch language (automatically downloads & SHA-256 verifies the pack)
./scripts/configure.sh lang en
./scripts/configure.sh lang ru
./scripts/configure.sh lang de
./scripts/configure.sh lang random

# Switch voice / faction
./scripts/configure.sh faction undead
./scripts/configure.sh faction random

# Preview current config or any language/voice
./scripts/configure.sh test
./scripts/configure.sh test en human
./scripts/configure.sh test de undead

# Adjust volume (0.0 – 1.0) or cooldown (seconds)
./scripts/configure.sh volume 0.5
./scripts/configure.sh cooldown 2.0

# Use any custom local audio file
./scripts/configure.sh custom-sound ~/Music/my-alert.mp3

# Mute / unmute
./scripts/configure.sh disable
./scripts/configure.sh enable
```

## Uninstall

```bash
./scripts/install-t3.sh --uninstall
```

If you used `--mute-t3`, re-enable T3 Code's built-in sound in **Settings → General → Thread notifications** (a backup is kept at `~/.t3/userdata/client-settings.json.bak`).

## Contributing More Languages

Want to add missing factions (e.g., *Research complete* in French, Spanish, Polish, Korean, Chinese, Italian, or Japanese)? Open a PR adding verified `.wav` / `.mp3` entries and SHA-256 hashes to [`scripts/catalog.json`](scripts/catalog.json)!

## License & Audio Attribution

Plugin source code is licensed under **MIT**. Warcraft III audio files are **not committed to this repository**; `./scripts/fetch-sounds.sh` fetches them locally on demand with SHA-256 verification from open community archives ([`PeonPing/og-packs`](https://github.com/PeonPing/og-packs), [`ZephyrVentum/Warcraft3-Soundboard`](https://github.com/ZephyrVentum/Warcraft3-Soundboard), [`CorrieJ98/HereBeGoblins`](https://github.com/CorrieJ98/HereBeGoblins), [`gizmax/claude-code-wc3-sounds`](https://github.com/gizmax/claude-code-wc3-sounds), [`lucaspwo/open-peon-war3PT_BR`](https://github.com/lucaspwo/open-peon-war3PT_BR), [`hekkim/openpeon-wc3-peon-kr`](https://github.com/hekkim/openpeon-wc3-peon-kr)). Warcraft III audio assets are © Blizzard Entertainment.
