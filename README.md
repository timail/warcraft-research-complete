<p align="center">
  <img src="assets/logo.svg" alt="Warcraft Research Complete" width="88" height="88" />
</p>

<h1 align="center">Warcraft Research Complete</h1>

<p align="center">
  <strong>Babylon Mode by default</strong> for <strong>T3 Code</strong> &amp; <strong>Google Antigravity</strong>.<br/>
  Every time your coding agent finishes a turn, an authentic <strong>Warcraft III</strong> voice announces completion in a <strong>different random language</strong> — never repeating twice in a row.
</p>

<p align="center">
  <a href="https://timail.github.io/warcraft-research-complete/"><strong>🎲 Try the Interactive Babylon Soundboard (hear it in 2 seconds!)</strong></a>
</p>

<p align="center">
  <a href="https://github.com/timail/warcraft-research-complete/actions/workflows/ci.yml"><img src="https://github.com/timail/warcraft-research-complete/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="https://github.com/timail/warcraft-research-complete/actions/workflows/link-check.yml"><img src="https://github.com/timail/warcraft-research-complete/actions/workflows/link-check.yml/badge.svg" alt="Audio Links" /></a>
  <a href="https://github.com/timail/warcraft-research-complete/releases/latest"><img src="https://img.shields.io/github/v/release/timail/warcraft-research-complete?color=f5b942" alt="Latest Release" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT License" /></a>
</p>

<p align="center">
  <strong>English</strong> ·
  <a href="docs/README.ru.md">Русский</a> ·
  <a href="docs/README.zh-cn.md">简体中文</a>
</p>

---

## Quick Install (30 seconds — Babylon Mode out of the box)

> **Compatibility:** Works with **Google Antigravity** inside **T3 Code**, **Antigravity CLI**, and **Antigravity App** on **macOS & Linux** (WSL fallback included; native Windows installer planned). *Using Claude Code or Codex in T3 Code? This plugin currently hooks Antigravity's native `Stop` event only.*

```bash
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete

# Downloads all 7 authentic completion languages (30 SHA-256 verified clips),
# installs into T3 Code's Antigravity profile in Babylon Mode, and mutes T3's default chime:
./scripts/install-t3.sh --mute-t3
```

Open a new thread in T3 Code and let your agent finish a turn — **Tower of Babel unlocked.**
Once installed, you can manage everything from anywhere via `warcraft-sound` (or delete the cloned folder):

```bash
warcraft-sound test                  # Spin Babylon Mode right now
warcraft-sound list                  # Browse all languages, quotes & translations
warcraft-sound volume 0.5            # Adjust volume (0.0 – 1.0)
warcraft-sound mute                  # Silence alerts (warcraft-sound enable to resume)
```

---

## Lowkey Option: Pick Specific Languages (or Just One)

Love Babylon chaos, or prefer only a couple languages — or a single classic dub? Switching takes one command (both at install time and anytime later):

```bash
# Limit Babylon Mode to your favorite subset:
warcraft-sound langs en,ru,zh-cn
./scripts/install-t3.sh --langs en,ru,zh-cn --mute-t3

# Special case — lock to a single language (and optionally a specific faction):
warcraft-sound langs ru
warcraft-sound faction undead
./scripts/install-t3.sh --lang en --faction human --mute-t3

# Back to full Babylon Mode anytime:
warcraft-sound babylon
```

You can also ask your agent directly in chat via the bundled `/warcraft-sound` skill (e.g. *"test warcraft sound"*, *"set warcraft volume to 0.5"*, *"switch warcraft languages to en,ru,zh-cn"*).

---

## Authentic Completion Pool (7 Languages, 30 Verified Clips)

Every clip in default Babylon Mode is a **genuine, verified Blizzard Warcraft III / Reforged completion voice line** (zero TTS, zero "ready to work" fillers on completion), sampled **uniformly by language** so 8-voice languages never drown out 1-voice languages:

| Flag | Code | Language | Authentic Completion Voices | Verified Quotes |
| :---: | :--- | :--- | :--- | :--- |
| 🇬🇧 | `en` | English | `human`, `orc`, `undead`, `nightelf`, `naga`, `peon`, `peasant`, `acolyte` | *"Research complete."* · *"Research finished."* · *"Work complete."* · *"Job's done!"* · *"Summoning is complete."* |
| 🇷🇺 | `ru` | Русский | `human`, `orc`, `undead`, `nightelf`, `naga`, `peon`, `peasant`, `acolyte` | *«Исследование завершено.»* · *«Дело сделано!»* · *«Готово!»* · *«Постройка завершена.»* |
| 🇨🇳 | `zh-cn` | 简体中文 *(Reforged WAV)* | `human`, `orc`, `undead`, `nightelf`, `naga`, `peon`, `peasant`, `acolyte` | *「研究完成。」* · *「研究完毕。」* · *「搞定了！」* · *「建好了！」* · *「召唤完毕。」* |
| 🇩🇪 | `de` | Deutsch | `undead`, `acolyte` | *"Forschung abgeschlossen."* · *"Die Beschwörung ist abgeschlossen."* |
| 🇫🇷 | `fr` | Français | `human`, `orc` | *"Travail terminé."* · *"Travail terminé !"* |
| 🇨🇿 | `cs` | Čeština | `human` | *"Jsem hotov!"* |
| 🇧🇷 | `pt-br` | Português (BR) | `human` | *"Tarefa cumprida!"* |

> **Bonus unit-ready clips** (`ko`, `es`, `pl`, `de/orc`, `cs/orc` — 7 clips) are tagged `"event": "ready"` and excluded from default Babylon completions so your agent never yells *"Off to work!"* right when it finishes. Opt in anytime with `warcraft-sound include-ready on` or `warcraft-sound lang ko`.

### Wanted: Authentic Warcraft III Completion Dubs (PRs Welcome!)

Help expand Babylon Mode with **100% authentic** Blizzard WC3 *Research complete* / *Work complete* / *Job's done* clips (`.wav` or `.mp3`, verified SHA-256, no AI TTS):

- **🇪🇸 Spanish (`es`)** — *«¡Investigación completada!» / «¡Trabajo terminado!»*
- **🇵🇱 Polish (`pl`)** — *«Badania zakończone.» / «Praca zakończona.»*
- **🇰🇷 Korean (`ko`)** — *«업그레이드 완료.» / «일 끝!»*
- **🇮🇹 Italian (`it`)** — *«Ricerca completata.» / «Lavoro completato.»*
- **🇹🇼 Traditional Chinese (`zh-tw`)** — *«研究完成。»*
- **🇫🇷 / 🇨🇿 / 🇧🇷** — *Research complete* faction announcers (`Knight` / `Grunt` / `Necromancer` / `Sentinel`)

👉 [Submit an authentic dub via Issue Form](https://github.com/timail/warcraft-research-complete/issues/new?template=new-voice.yml) or open a PR to [`scripts/catalog.json`](scripts/catalog.json).

---

<details>
<summary><strong>How it works under the hood (T3 Code &amp; Antigravity architecture)</strong></summary>

- **Why not edit T3 Code's `app.asar`?** T3 Code hardcodes its two notification MP3s inside a signed, notarized `ElectronAsarIntegrity` bundle (see [`pingdotgg/t3code` Discussion #29374](https://github.com/pingdotgg/t3code/discussions/29374) & [#6686](https://github.com/pingdotgg/t3code/discussions/6686)).
- **Why not a background file watcher?** Legacy adapters poll conversation files with `fswatch` / Python `watchdog` daemons and don't see T3 Code's isolated Antigravity profile ([`t3code#28116`](https://github.com/pingdotgg/t3code/issues/28116)). This plugin uses Antigravity's **native `Stop` lifecycle hook**: **~45 ms**, zero background daemon, zero `.bashrc` edits.
- **No Bluetooth 30-second audio leak:** Unlike Electron's Web Audio `AudioContext` ([`t3code#54495`](https://github.com/pingdotgg/t3code/issues/54495)), detached `afplay` releases macOS Core Audio immediately when the 1–2s clip ends.
- **T3 Code safe:** Installs under `<profile>/config/plugins/` (NOT `config/hooks.json`), so T3 Code's built-in Antigravity text generation (thread titles, commit messages) stays enabled while internal `t3-antigravity-text-*` helper runs and subagents (`rootConversationId`) are skipped automatically.
- **Zero Blizzard binaries in Git:** Audio files are fetched locally on demand from immutable commit-SHA-pinned URLs with strict SHA-256 verification and partial-failure resilience.
- **Note on `--mute-t3`:** If T3 Code Desktop is running while you run `--mute-t3`, restart T3 Code (or toggle **Settings → General → Thread notifications → Off**), since Electron caches `client-settings.json` in memory. If you also use Claude Code or Codex in T3 Code, note that muting T3's global chime silences them too.

</details>

<details>
<summary><strong>Other install modes &amp; uninstall</strong></summary>

```bash
# Install for BOTH T3 Code and standalone Antigravity CLI/App:
./scripts/install-t3.sh --t3 --agy --mute-t3

# Install for a single project workspace only (.agents/plugins/):
./scripts/install-t3.sh --workspace /path/to/project

# Standalone Antigravity CLI/App via GitHub URL (run fetch-sounds.sh once after to pre-warm cache):
agy plugin install https://github.com/timail/warcraft-research-complete

# Uninstall (and optionally restore T3 Code's original notificationMode):
./scripts/install-t3.sh --uninstall --restore-t3
```

</details>

## License & Audio Attribution

Plugin source code is licensed under **MIT** ([`LICENSE`](LICENSE)). Warcraft III audio files are **not committed to this repository**; [`scripts/fetch.py`](scripts/fetch.py) downloads them locally on demand from commit-pinned open community archives ([`PeonPing/og-packs`](https://github.com/PeonPing/og-packs), [`ZephyrVentum/Warcraft3-Soundboard`](https://github.com/ZephyrVentum/Warcraft3-Soundboard), [`CorrieJ98/HereBeGoblins`](https://github.com/CorrieJ98/HereBeGoblins), [`LoveBeforT/war3-chinese-voice`](https://github.com/LoveBeforT/war3-chinese-voice), [`gizmax/claude-code-wc3-sounds`](https://github.com/gizmax/claude-code-wc3-sounds), [`lucaspwo/open-peon-war3PT_BR`](https://github.com/lucaspwo/open-peon-war3PT_BR), [`hekkim/openpeon-wc3-peon-kr`](https://github.com/hekkim/openpeon-wc3-peon-kr), [`hekkim/openpeon-wc3-peasant-kr`](https://github.com/hekkim/openpeon-wc3-peasant-kr)) with SHA-256 verification. Warcraft III audio assets are © Blizzard Entertainment.
