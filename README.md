<p align="center">
  <img src="assets/logo.svg" alt="Warcraft Research Complete" width="88" height="88" />
</p>

<h1 align="center">Warcraft Research Complete</h1>

<p align="center">
  <strong>Warcraft III "Research complete" in Babylon Mode</strong> — zero-daemon native hooks for
  <strong>T3 Code</strong>, <strong>OpenCode</strong> (open models), <strong>Claude Code</strong>, <strong>Codex</strong>, <strong>Cursor</strong>, <strong>Antigravity</strong> &amp; <strong>zsh/fish</strong>.<br/>
  Every time your coding agent finishes a turn, an authentic <strong>Warcraft III</strong> voice announces completion in a <strong>different random language</strong> — never repeating twice in a row.
</p>

<p align="center">
  <a href="https://timail.github.io/warcraft-research-complete/"><img src="https://img.shields.io/badge/%F0%9F%8E%B2_Babylon_Soundboard_%C2%B7_4--Agent_Swarm_%C2%B7_Blind_Quiz-f5b942?style=for-the-badge&amp;logoColor=080d1a" alt="Try Interactive Babylon Soundboard" /></a>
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

## Quick Install (1 Command — Babylon Mode Out of the Box)

```bash
# Homebrew (macOS / Linux — recommended, puts `warcraft-sound` directly on PATH):
brew install timail/tap/warcraft-sound
warcraft-sound install

# Or zero-clone via uvx:
uvx --from git+https://github.com/timail/warcraft-research-complete warcraft-sound install

# Or from source:
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete && ./scripts/install.sh

# Optional: also silence T3 Code's built-in chime (only when all enabled T3 providers are hooked):
warcraft-sound install --mute-t3
```

Auto-detects & wires **T3 Code, OpenCode, Claude Code, Codex, Cursor & Antigravity**, downloads **7 authentic completion languages (30 SHA-256 verified clips)**, and installs the provider-neutral `warcraft-sound` CLI. Automatically stays silent during Zoom/Meet calls (`quietOnCalls: true`, 0 macOS permission prompts). Start a new session or thread — **Tower of Babel unlocked.** *(Try [the live Soundboard](https://timail.github.io/warcraft-research-complete/) for `⚡ 4-Agent Swarm`, `🎯 Blind Quiz`, and shareable `#zh-cn/peon` links!)*

---

## Supported Providers (Zero Background Daemons)

| Provider | Scope | Native Hook |
| :--- | :--- | :--- |
| **OpenCode** *(Ollama, DeepSeek, Qwen, GLM)* | T3 Code & CLI | Dual v1/v2 plugin (`plugins/`) |
| **Claude Code** | T3 Code & CLI | `Stop` (`~/.claude/settings.json`) |
| **Codex** | T3 Code & CLI | `Stop` (`~/.codex/hooks.json`, zero TOML edits) |
| **Cursor** | T3 Code & IDE | `stop` (`~/.cursor/hooks.json`, version 1) |
| **Antigravity** | T3 Code & CLI | `Stop` plugin (`hooks.json` + `/warcraft-sound`) |
| **Long shell builds** *(cargo, docker, pytest)* | `zsh` & `fish` | Opt-in `warcraft-sound shell-hook zsh\|fish` |
| **Any CLI** *(Pi, Gemini CLI, scripts)* | Anywhere | `warcraft-sound play` |

Manage everything anytime via `warcraft-sound`:

```bash
warcraft-sound test                  # Spin Babylon Mode right now (ignores cooldown & quietOnCalls)
warcraft-sound snooze 1h             # Pause alerts for 1 hour (auto-resumes; `snooze off` to cancel)
warcraft-sound play                  # Universal one-shot trigger (respects quietOnCalls & cooldown)
warcraft-sound list                  # Browse all languages, quotes & translations
warcraft-sound sync                  # Auto-wire providers you add next week (no re-clone!)
warcraft-sound doctor                # Verify Python, audio backend, clips, hooks & T3 coverage
warcraft-sound shell-hook zsh        # Print opt-in zsh/fish snippet for commands >= 30s (no rc edits)
warcraft-sound import ~/wc3-audio    # Offline SHA-256 import from local audio folder (zero network)
warcraft-sound volume 0.5            # Adjust volume (0.0 – 1.0)
warcraft-sound mute                  # Silence alerts (`warcraft-sound enable` to resume)
```

---

## Lowkey Option: Pick Specific Languages (or Just One)

Love Babylon chaos, or prefer only a couple languages — or a single classic dub? Switching takes one command:

```bash
# Limit Babylon Mode to your favorite subset:
warcraft-sound langs en,ru,zh-cn
./scripts/install.sh --langs en,ru,zh-cn

# Special case — lock to a single language (and optionally a specific faction):
warcraft-sound langs ru
warcraft-sound faction undead
./scripts/install.sh --lang en --faction human

# Back to full Babylon Mode anytime:
warcraft-sound babylon
```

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

## Honest Limitations & Notes

- **OS focus:** Built and battle-tested for **macOS & Linux** (WSL fallback included; dedicated native Windows installer & MCI playback coming next).
- **T3 Code `delegate_task` on Claude / Codex:** T3 Code launches delegated child threads as separate top-level Claude/Codex sessions (while native `Agent` / `SubAgent` subagents *are* filtered). Our cross-provider locked `cooldownSec` (default `2.0s`) prevents overlapping audio bursts.
- **OpenCode v2 built-in sound:** To mute OpenCode v2's default sound, set `"attention": { "sound": false }` (or `"plugins": ["*", "-opencode.notifications"]`) in `~/.config/opencode/cli.json` (not `opencode.json`) and restart OpenCode / T3 Code.
- **Antigravity-only T3 note (PR `#39082`):** Upcoming T3 Code PR [`#39082`](https://github.com/pingdotgg/t3code/pull/39082) checks plugin `hooks.json` in `isAntigravityTextGenerationAvailable`. If Antigravity is your *sole* enabled T3 provider, thread title generation may pause once `#39082` lands (enabling any second provider lets T3 auto-fallback, or use `--workspace <dir>`).

<details>
<summary><strong>How it works under the hood (zero daemons, zero Blizzard binaries)</strong></summary>

- **Privacy & supply-chain hardening ([`SECURITY.md`](SECURITY.md)):** Hooks **never** read, log, or transmit prompts, `last_assistant_message`, `transcript_path`, or raw session titles. Every audio clip is commit-SHA pinned and SHA-256 verified (both locally and via Fetch Subresource Integrity in the Soundboard); `--offline` / `--skip-fetch` sets `"autoFetch": false` for air-gapped or corporate-proxy hosts.
- **Meeting-safe by default (`quietOnCalls` + `snooze`):** Checks active microphone input via macOS `CoreAudio.framework` `ctypes` (`kAudioProcessPropertyIsRunningInput`, **0 TCC permission prompts**, zero false positives from music/YouTube on duplex headsets) or Linux `/proc/asound` + `pactl` (ignoring `.monitor` streams), so alerts never yell *"Work complete!"* mid-call. Toggle via `warcraft-sound quiet-on-calls off` or pause cleanly with `warcraft-sound snooze 30m`.
- **Zero background daemons:** No `fswatch`/`watchdog` watchers, no reading T3's `statev2.sqlite` (avoiding `SQLITE_BUSY` backup contention like `t3code#58198`), no automatic `.bashrc`/`.zshrc` edits. Every installed provider fires its own native completion hook (`python3 -S -B`, ~37–45 ms on Apple Silicon) pointing at a single XDG core (`~/.local/share/warcraft-research-complete/app/`) with absolute Python paths safe for GUI apps (repo-root `hooks.json` stays relative so standalone `agy plugin install` also works).
- **Zero-clobber hook merging:** Claude (`settings.json`) and Codex (`hooks.json`, Serde `deny_unknown_fields`-safe; T3 symlinks `~/.codex/hooks.json` into shadow homes automatically) are merged atomically with one-time backups and surgical `--wrc-managed` cleanup. Existing hooks and GNU Stow/chezmoi symlinks are preserved; corrupt JSON is never overwritten.
- **No Bluetooth 30-second audio leak:** Unlike Electron's Web Audio `AudioContext` ([`t3code#54495`](https://github.com/pingdotgg/t3code/issues/54495)), detached `afplay` releases macOS Core Audio immediately when the 1–2s clip ends.
- **Clean helper filtering:** Automatically skips T3 Code's internal title/commit generation across Antigravity (`t3-antigravity-text-*`), OpenCode (`"T3 Code *"`), Claude (`disableAllHooks`), and Codex (`features.hooks=false` / `features.codex_hooks=false`).
- **Coverage-gated `--mute-t3`:** Refuses to globally mute T3 Code's built-in chime if you still have enabled unhooked T3 providers (pass `--mute-t3=force` to override; restart T3 Desktop if running).

</details>

<details>
<summary><strong>Targeted installs, Antigravity URL install &amp; clean uninstall</strong></summary>

```bash
# Install for specific provider(s) only:
./scripts/install.sh --only opencode
./scripts/install.sh --only claude,codex --mute-t3

# Preview every change without touching disk:
./scripts/install.sh --dry-run

# Install core + `warcraft-sound play` CLI only (no provider hooks):
./scripts/install.sh --cli-only

# Install for a single project workspace only (.agents/plugins/):
./scripts/install.sh --workspace /path/to/project

# Standalone Antigravity CLI/App directly via GitHub URL (does not install ~/.local/bin/warcraft-sound):
agy plugin install https://github.com/timail/warcraft-research-complete

# Surgical uninstall (and restore T3 Code's original notificationMode):
warcraft-sound uninstall --restore-t3
```

</details>

## License & Audio Attribution

Plugin source code is licensed under **MIT** ([`LICENSE`](LICENSE)). Warcraft III audio files are **not committed to this repository**; [`scripts/fetch.py`](scripts/fetch.py) downloads them locally on demand from commit-pinned open community archives ([`PeonPing/og-packs`](https://github.com/PeonPing/og-packs), [`ZephyrVentum/Warcraft3-Soundboard`](https://github.com/ZephyrVentum/Warcraft3-Soundboard), [`CorrieJ98/HereBeGoblins`](https://github.com/CorrieJ98/HereBeGoblins), [`LoveBeforT/war3-chinese-voice`](https://github.com/LoveBeforT/war3-chinese-voice), [`gizmax/claude-code-wc3-sounds`](https://github.com/gizmax/claude-code-wc3-sounds), [`lucaspwo/open-peon-war3PT_BR`](https://github.com/lucaspwo/open-peon-war3PT_BR), [`hekkim/openpeon-wc3-peon-kr`](https://github.com/hekkim/openpeon-wc3-peon-kr), [`hekkim/openpeon-wc3-peasant-kr`](https://github.com/hekkim/openpeon-wc3-peasant-kr)) with SHA-256 verification. Warcraft III audio assets are © Blizzard Entertainment.
