<p align="center">
  <img src="assets/logo.svg" alt="Warcraft Research Complete" width="96" height="96" />
</p>

<h1 align="center">Warcraft Research Complete</h1>

<p align="center">
  Native <strong>Google Antigravity</strong> plugin for <strong>T3 Code</strong>, <strong>Antigravity CLI</strong>, and <strong>Antigravity App</strong> that plays authentic <strong>Warcraft III</strong> completion voice lines (<em>"Research complete"</em> / <em>"Job's done"</em>) across <strong>10 languages</strong> — including <strong>Babylon Mode</strong> for a different random language on every turn.
</p>

<p align="center">
  <strong>English</strong> ·
  <a href="docs/README.ru.md">Русский</a> ·
  <a href="docs/README.zh-cn.md">简体中文</a> ·
  <a href="docs/README.de.md">Deutsch</a> ·
  <a href="docs/README.fr.md">Français</a> ·
  <a href="docs/README.es.md">Español</a> ·
  <a href="docs/README.pt-br.md">Português (BR)</a> ·
  <a href="docs/README.cs.md">Čeština</a> ·
  <a href="docs/README.pl.md">Polski</a> ·
  <a href="docs/README.ko.md">한국어</a>
</p>

---

## Highlights

- **Babylon Mode (`babylon` / `вавилон`)**: Picks a **uniformly random language** on every completed turn (so 8-voice languages never drown out 1-voice languages) and **never repeats the same language twice in a row**. Optionally filter to a custom language subset (`babylon en,ru,zh-cn,de,fr`).
- **100% Authentic Official Warcraft III Audio**: All **37 voice clips across 10 languages** are genuine Blizzard Warcraft III / Reforged localized voice lines (zero TTS, zero English fallbacks masquerading as another language).
- **Zero Background Daemons**: Uses Antigravity's native `Stop` lifecycle hook (~45 ms, fully detached audio playback via `afplay` on macOS, `pw-play`/`paplay`/`ffplay`/`mpg123`/`aplay` on Linux, PowerShell on Windows) — no `fswatch` or Python `watchdog` daemon required.
- **Built for T3 Code**:
  - Works around T3 Code's hardcoded `app.asar` notification chime ([`pingdotgg/t3code#376`](https://github.com/pingdotgg/t3code/issues/376)) without modifying the signed app bundle.
  - Installs under `<profile>/config/plugins/` (instead of `config/hooks.json`), preserving T3 Code's built-in Antigravity text generation (thread titles, commit messages) and automatically skipping internal `t3-antigravity-text-*` helper runs.
  - Skips subagents via `rootConversationId`, skips `USER_CANCELED` / non-idle stops, and prevents overlapping audio across parallel threads via a configurable cooldown.
- **Clean MIT Repo**: Blizzard audio binaries are never committed; `./scripts/fetch-sounds.sh` downloads only the pack(s) you want with strict SHA-256 verification.

## Supported Languages & Voices (10 languages, 37 verified clips)

| Code | Language | Voices (`--faction`) | Authentic Quotes |
| :--- | :--- | :--- | :--- |
| `en` | English | `human`, `orc`, `undead`, `nightelf`, `naga`, `peon`, `peasant`, `acolyte`, `random` | *"Research complete."* · *"Research finished."* · *"Work complete."* · *"Job's done!"* · *"Summoning is complete."* |
| `ru` | Русский | `human`, `orc`, `undead`, `nightelf`, `naga`, `peon`, `peasant`, `acolyte`, `random` | *«Исследование завершено.»* · *«Дело сделано!»* · *«Готово!»* · *«Постройка завершена.»* |
| `zh-cn` | 简体中文 | `human`, `orc`, `undead`, `nightelf`, `naga`, `peon`, `peasant`, `acolyte`, `random` | *「研究完成。」* · *「研究完毕。」* · *「搞定了！」* · *「建好了！」* · *「召唤完毕。」* |
| `de` | Deutsch | `undead`, `acolyte`, `orc`, `random` | *"Forschung abgeschlossen."* · *"Die Beschwörung ist abgeschlossen."* · *"Bereit zur Arbeit."* |
| `fr` | Français | `human`, `orc`, `random` | *"Travail terminé."* · *"Travail terminé !"* |
| `cs` | Čeština | `human`, `orc`, `random` | *"Jsem hotov!"* · *"Můžu se do toho pustit."* |
| `ko` | 한국어 | `human`, `orc`, `random` | *"작업 준비 끝."* · *"준비 완료!"* |
| `es` | Español | `orc`, `human`, `random` | *"¡Listo para la acción!"* · *"¡A trabajar!"* |
| `pt-br` | Português (BR) | `human` | *"Tarefa cumprida!"* |
| `pl` | Polski | `orc` | *"Ja to zrobię!"* |
| **`babylon`** | **Babylon Mode** | Any / `random` | **Different random language on every turn — never repeats twice in a row!** |

## Quick Install (T3 Code)

```bash
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete

# Option A: Enable Babylon Mode (downloads all 10 languages & mutes T3's default chime)
./scripts/install-t3.sh --babylon --mute-t3

# Option B: Single language (auto-detects your OS locale, or pass --lang en / ru / zh-cn / de / ...)
./scripts/install-t3.sh --lang en --mute-t3
```

Start a new thread in T3 Code (or reload T3 Code) and enjoy!

### More Install Options

```bash
# Pick language & voice explicitly
./scripts/install-t3.sh --lang ru --faction undead --mute-t3
./scripts/install-t3.sh --lang zh-cn --faction human --mute-t3

# Install for BOTH T3 Code and standalone Antigravity CLI/App
./scripts/install-t3.sh --babylon --t3 --agy --mute-t3

# Install for a single project workspace only (.agents/plugins/)
./scripts/install-t3.sh --workspace /path/to/your/project --babylon

# Install directly via Antigravity CLI (standalone Antigravity CLI / App)
agy plugin install https://github.com/timail/warcraft-research-complete
```

## Configuration & Babylon Mode

Settings live in `~/.config/warcraft-research-complete/config.json`. Manage them from your terminal or directly in chat via the bundled `/warcraft-sound` skill:

```bash
# Enable Babylon Mode across all 10 languages (or a custom subset)
./scripts/configure.sh babylon
./scripts/configure.sh babylon en,ru,zh-cn,de,fr

# Test Babylon Mode (run several times — guarantees a different language each time!)
./scripts/configure.sh test babylon

# List all 10 languages, 37 voices, quotes, and download status
./scripts/configure.sh list

# Switch to a single language (auto-downloads & SHA-256 verifies the pack)
./scripts/configure.sh lang zh-cn
./scripts/configure.sh faction undead

# Adjust volume (0.0 – 1.0) or cooldown (seconds)
./scripts/configure.sh volume 0.5
./scripts/configure.sh cooldown 2.0

# Use any custom local .wav / .mp3 / .aiff sound file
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

## Contributing More Authentic Languages

Have genuine Warcraft III voice rips in **Italian (`it`)**, **Traditional Chinese (`zh-tw`)**, or missing *Research complete* factions in `fr` / `es` / `de` / `pl` / `ko` / `cs` / `pt-br`? Open a PR adding verified `.wav` / `.mp3` entries and SHA-256 checksums to [`scripts/catalog.json`](scripts/catalog.json)!

## License & Audio Attribution

Plugin source code is licensed under **MIT**. Warcraft III audio files are **not committed to this repository**; `./scripts/fetch-sounds.sh` fetches them locally on demand with SHA-256 verification from open community archives ([`PeonPing/og-packs`](https://github.com/PeonPing/og-packs), [`ZephyrVentum/Warcraft3-Soundboard`](https://github.com/ZephyrVentum/Warcraft3-Soundboard), [`CorrieJ98/HereBeGoblins`](https://github.com/CorrieJ98/HereBeGoblins), [`LoveBeforT/war3-chinese-voice`](https://github.com/LoveBeforT/war3-chinese-voice), [`gizmax/claude-code-wc3-sounds`](https://github.com/gizmax/claude-code-wc3-sounds), [`lucaspwo/open-peon-war3PT_BR`](https://github.com/lucaspwo/open-peon-war3PT_BR), [`hekkim/openpeon-wc3-peon-kr`](https://github.com/hekkim/openpeon-wc3-peon-kr), [`hekkim/openpeon-wc3-peasant-kr`](https://github.com/hekkim/openpeon-wc3-peasant-kr)). Warcraft III audio assets are © Blizzard Entertainment.
